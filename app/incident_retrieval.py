from sentence_transformers import SentenceTransformer
from app.incident_store import get_verified_cases
from app.retrieval import (
    load_embedding_model,
    encode_chunks,
    build_index,
    search_documents
)
def prepare_case_index(
        model:SentenceTransformer
)->dict:
    cases =get_verified_cases()
    if not cases:
        raise Exception("没有已核对案例，请先导入案例")
    chunks=[]
    for case in cases:
        text = (
            f"标题：{case['title']}\n"
            f"症状：{case['symptom']}\n"
            f"环境：{case['environment']}"
        )
        chunks.append({
            "text": text,
            "resource":case["source_ref"],
            "page":None,
            "chunk_id":case["id"],
            "case_id":case["id"],
            "title":case["title"],
            "case_kind":case["case_kind"],
            "project_version":case["project_version"],
        })
    matrix = encode_chunks(
        model=model,
        chunks=chunks,
    )
    index = build_index(matrix)
    return {
        "model":model,
        "index":index,
        "chunks":chunks,
    }
def main():
    print("开始加载Embedding模型")
    model = load_embedding_model()
    resources = prepare_case_index(model)
    print("案例索引数量：",resources["index"].ntotal)
    print("向量维度：",resources["index"].d)

    questions = [
        "模拟模型超时时出现 exception causes must "
        "derive from BaseException，应该检查哪里？",

        "案例导入后提示回读不一致，读取结果是 "
        "sqlite3.Row，应该怎么处理？",
    ]
    for question in questions:
        results = search_documents(
            model=model,
            index=resources["index"],
            chunks=resources["chunks"],
            question=question,
            top_k=1
        )
        print("\n检索问题：", question)
        for item in results:
            print("候选案例编号：", item["case_id"])
            print("标题：", item["title"])
            print("相似度：", round(item["score"], 4))
            print("候选摘要：")
            print(item["text"])

if __name__ == "__main__":
    main()