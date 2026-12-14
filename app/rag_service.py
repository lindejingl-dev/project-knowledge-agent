from pathlib import Path
from openai import OpenAI

from app.document_processing import (
    clean_document,
    load_document,
    split_document
)
from app.grounding import build_context,build_source_map,validate_answer
from app.model_client import create_client,request_answer
from app.record_store import get_record,init_db,save_record
from app.retrieval import (
    build_index,
    encode_chunks,
    load_embedding_model,
    search_documents
)
from app import config

#模型，构建FAISS 向量索引，文本块
def prepare_rag(docs_dir:str|Path)->dict:
    init_db()
    raw_documents = load_document(docs_dir)
    documents = clean_document(raw_documents)
    chunks = split_document(documents,chunk_size=400,overlap=80)

    model = load_embedding_model()
    matrix = encode_chunks(model,chunks)
    index = build_index(matrix)

    return {
        "model":model,
        "index":index,
        "chunks":chunks,
    }
#对切割后的文本整理->text,得到模型答案，保存数据到数据库
def ask_question(
        resource:dict,
        client:OpenAI,
        question:str,
        top_k:int=config.RAG_TOP_K,
        original_question:str|None=None,
)->dict:
    results = search_documents(
        model=resource["model"],
        index=resource["index"],
        chunks=resource["chunks"],
        question=question,
        top_k=top_k
    )
    source_map = build_source_map(results)
    context = build_context(source_map)
    model_result = request_answer(client,question, context)
    validate_result = validate_answer(model_result,source_map)
    record_id = save_record(original_question or question,validate_result)

    return {
        "record_id":record_id,
        **validate_result,
        "history":[]
    }
#测试
if __name__ == "__main__":

    docs_dir = config.DOCS_DIR

    cases=[
        ("如何查看当前Python使用的解释器路径？", "answered"),
        ("本项目虚拟环境目录叫什么？生产服务器每月费用是多少？", "partial"),
        ("本项目生产服务器的公网IP地址是什么？", "no_answer"),
    ]
    with create_client() as client:
        print("开始准本模型，文本块和索引....")
        resource = prepare_rag(docs_dir)

        for question,expected_status in cases:
            result = ask_question(resource, client, question)
            record = get_record(result["record_id"])
            if record is None:
                raise RuntimeError("保存后未读到对应记录")
            assert record["question"] == question,"回读问题不一致"
            assert record["answer"] == result["answer"],"回读回答不一致"
            assert record["status"] == result["status"],"回读状态不一致"
            assert record["citations"]==result["citations"],"回读引用不一致"

            print("\n问题：",question)
            print("预期状态：",expected_status)
            print("实际状态：",result["status"])
            print("状态符合预期：",result["status"] == expected_status)
            print("回答：",result["answer"])
            print("引用数量：", len(result["citations"]))
            print("记录编号：", result["record_id"])
            print("通过：保存与回读一致")

    print("不存在的记录读取结果：", get_record(999999))
