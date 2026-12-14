import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI,HTTPException,Request
from fastapi import Path as APIPath

from fastapi.responses import FileResponse
from scipy._external.pyprima.common import history

from app.model_client import create_client
from app.rag_service import prepare_rag,ask_question
from app.record_store import get_record

from openai import (
    APIStatusError,
    APITimeoutError,
    APIConnectionError
)
from app.retrieval import QUERY_INSTRUCTION
from app.schemas import AskRequest, AskResponse, AgentAskRequest

from time import perf_counter
from app.logging_config import setup_logging
from app.config import DOCS_DIR,PROJECT_ROOT

from app.agent_service import run_agent
from app.incident_retrieval import prepare_case_index
from app.schemas import AgentModelAnswer,AgentAskResponse
from app.model_client import rewrite_question

HTML_FILE = PROJECT_ROOT / "web"/"demo.html"
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(PROJECT_ROOT / "logs")
    logger.info("服务启动，开始准备模型和索引")
    with create_client() as client:
        resources = prepare_rag(DOCS_DIR)
        app.state.client = client
        app.state.rag = resources
        logger.info(
            "资源准备完成：chunk_count=%s",
            len(resources["chunks"]),
        )
        try:
            try:
                app.state.case = prepare_case_index(
                    resources["model"]
                )
                logger.info(
                    "案例索引准备完成，案例数量：%s",
                    len(app.state.case["chunks"])
                )
            except Exception:
                app.state.case = None
                logger.exception("案例索引准备失败")
            yield
        finally:
            app.state.case = None
            resources.clear()
            logger.info("服务器关闭，资源已清理")

app = FastAPI(
    title="软件项目资料助手",
    lifespan=lifespan
)
@app.get("/health")
def health(request: Request)->dict:
    return {
        "status": "ok",
        "chunk_count":len(request.app.state.rag["chunks"]),
    }

@app.get("/records/{record_id}")
def read_record(record_id:int=APIPath(ge=1))->dict:
    try:
        record = get_record(record_id)
    except Exception as exc:
        logger.exception("读取问答记录失败")
        raise HTTPException(
            status_code=500,
            detail="读取记录失败，请稍后重试"
        )from exc
    if record is None:
        raise HTTPException(status_code=404,detail="记录不存在")
    return record

@app.post("/rag/ask",response_model =AskResponse)
def rag_ask(request: Request,data: AskRequest)->dict:
    started = perf_counter()
    try:
        # 获取之前的历史消息
        history = data.model_dump()["history"]
        resolved_question = rewrite_question(
            client=app.state.client,
            question=data.question,
            history=history,
        )
        if resolved_question is None:
            raise HTTPException(
                status_code=422,
                detail="无法确定追问对象，请补充具体信息"
            )
        print("原始问题：",data.question)
        print("改写问题：",resolved_question)
        resources = request.app.state.rag
        model = resources["model"]
        token_ids = model.tokenizer(
            QUERY_INSTRUCTION+resolved_question,
            truncation=False,
        )["input_ids"]
        if len(token_ids)>model.max_seq_length:
            raise HTTPException(
                status_code=422,
                detail="问题加检索说明超过模型输入上限，调整切割大小"
            )
        result = ask_question(
            resource=resources,
            client=request.app.state.client,
            question=resolved_question,
            top_k=data.top_k,
            original_question=data.question,
        )


        # 添加当前用户问题
        history.append({
            "role":"user",
            "content":data.question
        })
        # 添加当前模型回答
        history.append({
            "role":"assistant",
            "content":result["answer"]
        })
        result["history"] = history[-6:]
        elapsed = perf_counter() - started
        logger.info(
            "问答完成：record_id=%s,status=%s,"
            "citations=%s,elapsed=%.2fs",
            result["record_id"],
            result["status"],
            len(result["citations"]),
            elapsed,
        )
        return result
    except HTTPException:
        raise
    except APITimeoutError as exc:
        logger.warning("模型请求超时")
        raise HTTPException(
            status_code=504,
            detail="模型响应超时，请稍后重试"
        )from exc
    except APIStatusError as exc:
        logger.warning(
            "模型服务器响应异常，状态码=%s",
            exc.status_code
        )
        if exc.status_code in {429,503}:
            raise HTTPException(
                status_code=503,
                detail="模型服务暂时不可用，请稍后重试"
            )from exc
        raise HTTPException(
            status_code=502,
            detail="模型服务响应异常，请稍后重试"
        )from exc
    except APIConnectionError as exc:
        logger.warning("连接模型服务失败")
        raise HTTPException(
            status_code=502,
            detail="连接模型服务失败，请稍后重试"
        )from exc
    except Exception as exc:
        logger.exception("问答处理失败")
        raise HTTPException(
            status_code=500,
            detail="问答处理失败，请稍后重试"
        )from exc

@app.get("/demo",include_in_schema=False)
def demo_page():
    return FileResponse(
        HTML_FILE,
        media_type="text/html",
    )
@app.post(
    "/agent/ask",
    response_model=AgentAskResponse,
)
def agent_ask(
        data: AgentAskRequest,
        request: Request,
)->dict:
    state = request.app.state
    if state.case is None:
        raise HTTPException(
            status_code=503,
            detail="案例索引未准备完成"
        )
    try:
        result = run_agent(
            client=state.client,
            question=data.question,
            doc_resources=state.rag,
            case_resources=state.case,
        )
        logger.info(
            "Agent排除完成:status=%s,"
            "model_steps=%s,"
            "tool_call_count=%s,"
            "stop_reason=%s,",
            result["status"],
            result["model_steps"],
            result["tool_call_count"],
            result["stop_reason"],
        )
        return result
    except APITimeoutError as exc:
        logger.warning("Agent模型请求超时")
        raise HTTPException(
            status_code=504,
            detail="模型响应超时，请稍后重试"
        )from exc
    except APIStatusError as exc:
        logger.warning(
            "模型服务异常：%s",
            exc.status_code
        )
        if exc.status_code in {429,503}:
            raise HTTPException(
                status_code=503,
                detail="模型服务器暂时不可用"
            )from exc
        raise HTTPException(
            status_code=502,
            detail="模型服务器响应异常"
        )from exc
    except APIConnectionError as exc:
        logger.warning("连接模型服务器失败")
        raise HTTPException(
            status_code=502,
            detail="连接模型服务失败"
        )from exc
    except Exception as exc:
        logger.exception("Agent排查失败")
        raise HTTPException(
            status_code=500,
            detail="Agent排查失败，请稍后重试"
        )from exc
