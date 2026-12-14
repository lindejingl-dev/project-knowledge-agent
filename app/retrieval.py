from pathlib import Path

import json
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
from app.record_store import init_db, save_record, get_record

from app.document_processing import (
    clean_document,
    load_document,
    split_document,
)
from app.grounding import build_source_map,build_context
from app.model_client import create_client,request_answer
from app.grounding import validate_answer

#创建model
def load_embedding_model(
        model_name_or_path:str="BAAI/bge-small-zh-v1.5"
)->SentenceTransformer:
    return SentenceTransformer(
        model_name_or_path,
        device="cpu"
    )
#文本解析成向量
def encode_chunks(
        model:SentenceTransformer,
        chunks:list[dict]
)->np.ndarray:
    if not chunks:
        raise ValueError("没有可编码的文本")
    texts=[]
    for chunk in chunks:
        text = chunk["text"]
        if not isinstance(text, str) or not text.strip():
            raise ValueError("文本块必须是非空字符串")
        token_ids=model.tokenizer(
            text,
            truncation=False,
        )["input_ids"]
        if len(token_ids) > model.max_seq_length:
            raise ValueError(
                f"文本块{chunk['chunk_id']}超过模型输入上限:"
                f"{len(token_ids)}>{model.max_seq_length} Token,"
                "请搜小切块后重新编码"
            )
        texts.append(text)
    vectors = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    matrix = np.ascontiguousarray(vectors, dtype="float32")
    if matrix.ndim !=2 or matrix.shape[0] !=len(chunks):
        raise RuntimeError("向量的矩阵形状与文本块数量不匹配")
    return matrix

#建立faiss
def build_index(matrix:np.ndarray)->faiss.IndexFlatIP:
    if matrix.ndim != 2:
        raise ValueError("向量矩阵必须是二维数组")
    if matrix.shape[0] ==0 or matrix.shape[1] == 0:
        raise ValueError("向量矩阵不能为空")
    matrix = np.ascontiguousarray(matrix, dtype="float32")

    dimension = matrix.shape[1]
    index = faiss.IndexFlatIP(dimension)
    index.add(matrix)
    return index

#问题
QUERY_INSTRUCTION = "为这个句子生成表示以用于检索相关文章："
def encode_question(
        model:SentenceTransformer,
        question:str
)->np.ndarray:
    if not isinstance(question, str):
        raise ValueError("问题必须是字符串")
    question = question.strip()
    if not 1<=len(question)<=1000:
        raise ValueError("问题长度必须在1到1000个字符之间")
    query_text = QUERY_INSTRUCTION+question
    token_ids = model.tokenizer(
        query_text,
        truncation=False,
    )["input_ids"]
    if len(token_ids) > model.max_seq_length:
        raise ValueError("问题加检索说明后超过模型输入上限")
    vectors = model.encode(
        [query_text],
        convert_to_numpy=True,
        show_progress_bar=False,
        normalize_embeddings=True,
    )
    return np.ascontiguousarray(vectors, dtype="float32")
#根据问题和文档向量返回前top_k分数
def search_documents(
        model:SentenceTransformer,
        index:faiss.IndexFlatIP,
        chunks:list[dict],
        question:str,
        top_k:int = 3,
)->list[dict]:
    if type(top_k) is not int or not 1<=top_k<=10:
        raise ValueError("top_k 必须是1到10之间的整数")
    if index.ntotal != len(chunks):
        raise ValueError("索引向量数量与文本块数量不一致")
    if index.ntotal == 0:
        raise ValueError("索引中没有可检索的向量")
    query_matrix = encode_question(model,question)
    if query_matrix.shape[1] != index.d:
        raise ValueError("问题向量维度与索引维度不一致")
    k = min(top_k,index.ntotal)
    scores,positions = index.search(query_matrix,k)
    results = []
    for score, position in zip(scores[0],positions[0]):
        chunk = chunks[int(position)]
        result = {
            **chunk,
            "score":float(score)
        }
        results.append(result)
    return results

if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[1]
    docs_dir = project_root / "data"/"docs"
    raw_documents =load_document(docs_dir)
    documents = clean_document(raw_documents)
    chunks = split_document(documents,chunk_size=400,overlap=80)
    print("开始加载embedding模型.....")
    model = load_embedding_model()
    print("模型输入上限（Token）：",model.max_seq_length)

    matrix = encode_chunks(model,chunks)

    print("文本块数量：",len(chunks))
    print("向量矩阵形状：",matrix.shape)
    print("数据类型：",matrix.dtype)
    print("是否为连续内存：",matrix.flags["C_CONTIGUOUS"])
    print("各向量长度：",np.linalg.norm(matrix,axis=1))

    for position,chunk in enumerate(chunks):
        print(
            "矩阵行号：",position,
            "文本块编号：",chunk["chunk_id"],
            "来源：",chunk["resource"]
        )

    index = build_index(matrix)
    print("索引向量维度：",index.d)
    print("索引中向量的数量：",index.ntotal)

    question = "如何查看当前Python使用的解释器路径？"
    results = search_documents(
        model=model,
        index=index,
        chunks=chunks,
        question=question,
        top_k=3,
    )
    print("检索问题：",question)
    print("实际返回数量:",len(results))

    for rank,result in enumerate(results,start=1):
        print("排名：",rank)
        print("相似度分数:",round(result["score"],4))
        print("文本块编号：",result["chunk_id"])
        print("来源文件：",result["resource"])
        print("正文：")
        print(result["text"])
#不同切块大小对比，测试用
    print("\n开始切块大小对比")
    expected_command = 'python -c "import sys; print(sys.executable)"'
    for chunk_size in [400,300]:
        comparison_chunks=split_document(
            documents,
            chunk_size=chunk_size,
            overlap=80
        )
        comparison_matrix = encode_chunks(model,comparison_chunks)
        comparison_index = build_index(comparison_matrix)
        comparison_results = search_documents(
            model=model,
            index=comparison_index,
            chunks=comparison_chunks,
            question="如何查看当前Python使用的解释器路径？",
            top_k=1,
        )
        first_result = comparison_results[0]
        print("切块大小：", chunk_size)
        print("重叠长度：", 80)
        print("文本块数量：", len(comparison_chunks))
        print("首条文本块编号：", first_result["chunk_id"])
        print("首条分数：",round(first_result["score"],4))
        print(
            "首条是否包含完整检查命令：",
            expected_command in first_result["text"]
        )
        print("首条正文：")
        print(first_result["text"])

#字典转换成字符串
    source_map = build_source_map(results)
    context = build_context(source_map)
    print("\n本次引用编号与文本块的对应关系：")
    for citation_id , item in source_map.items():
        print(
            "引用编号：",citation_id,
            "文本块编号：",item["chunk_id"],
            "来源：",item["resource"],
        )
    print("\n准备提供给模型的参考资料：")
    print(context)

#模型返回答案
    with create_client() as client:
        model_result = request_answer(
            client=client,
            question=question,
            context=context,
        )
    print("\n模型返回的元素JSON结果：")
    print(
        json.dumps(
            model_result,
            ensure_ascii=False,
            indent=2
        )
    )
#校验答案，返回答案和他的来源
    validate_result = validate_answer(
        data=model_result,
        source_map=source_map
    )
    print("\n校验后的结果：")
    print(
        json.dumps(
            validate_result,
            ensure_ascii=False,
            indent=2
        )
    )
    # 使用模拟结果检查错误引用，不调用模型
    bad_result = {
        "status": "answered",
        "answer": "这是一条引用校验测试。",
        "citation_ids": [999],
    }
    try:
        validate_answer(bad_result,source_map)
    except RuntimeError as error:
        print("错误引用检查：",error)
    else:
        raise AssertionError("不存在的引用编号没有被拒绝")

    #数据库操作
    init_db()
    record_id= save_record(
        question=question,
        result=validate_result,
    )
    record = get_record(record_id)
    if record is None:
        raise RuntimeError("保存后没有读取到记录")
    assert record["question"] == question,"回读问题不一致"
    assert record["answer"] == validate_result["answer"],"回读答案不一致"
    assert record["status"] == validate_result["status"],"回读状态不一致"
    assert record["citations"] == validate_result["citations"],"回读引用不一致"

    print("保存后的记录编号：",record_id)
    print("通过：问答与引用回读一致")
    print("回读引用数量：",len(record["citations"]))