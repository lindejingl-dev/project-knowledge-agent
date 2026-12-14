from app.incident_store import get_case
from app.schemas import CaseDetailArgs,SearchArgs
from app.retrieval import search_documents
from app.incident_retrieval import prepare_case_index
from app import config
from app.rag_service import prepare_rag

def get_incident_case(case_id:int) -> dict:
    args =CaseDetailArgs.model_validate({
        "case_id":case_id,
    })
    case = get_case(args.case_id)
    if case is None or case["is_verified"] != 1:
        return {
            "status":"not_found",
            "case_id":args.case_id,
        }
    return {
        "status":"found",
        "evidence_id":f"C{case['id']}",
        "case":case,
    }

def search_incident_cases(
         resources:dict,
        query:str,
        top_k:int = 3,
)->dict:
    args = SearchArgs.model_validate({
        "query":query,
        "top_k":top_k,
    })
    if not resources["chunks"]:
        return {
            "status":"ok",
            "result":[]
        }
    matches = search_documents(
        model=resources["model"],
        index=resources["index"],
        chunks=resources["chunks"],
        question=args.query,
        top_k=args.top_k,
    )
    candidates =[]
    for item in matches:
        candidates.append({
            "case_id":item["case_id"],
            "title":item["title"],
            "summary":item["text"],
            "score":item["score"],
            "case_kind":item["case_kind"],
            "project_version":item["project_version"],
            "source_ref":item["resource"],
        })
    return {
        "status":"ok",
        "result":candidates
    }

def search_project_docs(
        resources:dict,
        query:str,
        top_k:int = 3,
)->dict:
    args = SearchArgs.model_validate({
        "query":query,
        "top_k":top_k,
    })
    if not resources["chunks"]:
        return {
            "status":"ok",
            "result":[]
        }
    matches = search_documents(
        model=resources["model"],
        index=resources["index"],
        chunks=resources["chunks"],
        question=args.query,
        top_k=args.top_k,
    )
    return {
        "status":"ok",
        "result":matches
    }

def main():
    print("开始准备文档资源")
    doc_resources = prepare_rag(config.DOCS_DIR)
    print("开始准备案例索引")
    case_resources = prepare_case_index(
        doc_resources["model"],
    )
    print("\n检查案例详情工具")
    result = get_incident_case(1)
    print("读取状态：",result["status"])
    if result["status"] == "found":
        print("详情依据编号:",result["evidence_id"])
    missing = get_incident_case(999999)
    print("不存在的案例:",missing)

    print("\n检查案例搜索工具")
    case_result = search_incident_cases(
        resources=case_resources,
        query="案例回读不一致，读取结果是 sqlite3.Row",
        top_k=1,
    )
    for candidate in case_result["result"]:
        print("候选案例编号：", candidate["case_id"])
        print("标题：", candidate["title"])

        detail = get_incident_case(candidate["case_id"])
        print("详情读取状态：",detail["status"])

        if detail["status"] == "found":
            print("详情依据编号：:",detail["evidence_id"])

    print("\n检查文档搜索工具")
    doc_result = search_project_docs(
        resources=doc_resources,
        query="问答记录保存在什么数据库文件中？表名是什么？",
        top_k=3,
    )
    print("返回文档片段数量：",len(doc_result["result"]))
    for item in doc_result["result"]:
        print("\n来源文件：", item["resource"])
        print("文本块编号：", item["chunk_id"])
        print("相似度：", round(item["score"], 4))
        print("正文预览：")
        print(item["text"][:200])

if __name__ == "__main__":
    main()