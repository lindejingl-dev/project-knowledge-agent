from pydantic import ValidationError


from app.schemas import ModelAnswer
def build_source_map(results:list[dict])->dict[int,dict]:
    source_map = {}
    for citation_id,result in enumerate(results,start=1):
        source_map[citation_id] = {
            "citation_id": citation_id,
            "resource": result["resource"],
            "page": result["page"],
            "chunk_id": result["chunk_id"],
            "text": result["text"]
        }
    return source_map

def build_context(source_map:dict[int,dict])->str:
    sections=[]
    for citation_id,item in source_map.items():
        section = (
            f"[资料{citation_id}]\n"
            f"来源文件:{item['resource']}\n"
            f"页码，{item['page']}\n"
            f"文本块编号：:{item['chunk_id']}\n"
            f"正文:\n{item['text']}\n"
        )
        sections.append(section)
    return "\n".join(sections)
#检查答案
def validate_answer(
        data:dict,
        source_map:dict[int,dict]
)->dict:
    try:
        parsed = ModelAnswer.model_validate(data)
    except ValidationError as exc:
        raise RuntimeError("模型返回的字段不符合约定") from exc
    if parsed.status=="no_answer" and parsed.citation_ids:
        raise RuntimeError("no_answer 的引用编号必须为空")
    if parsed.status in {"answered","partial"} and not parsed.citation_ids:
        raise RuntimeError("answered和partial必须提供引用编号")
    unique_ids =[]
    for citation_id in parsed.citation_ids:
        if citation_id not in source_map:
            raise RuntimeError(
                f"模型引用了本次不存在的编号资料：{citation_id}"
            )
        if citation_id not in unique_ids:
            unique_ids.append(citation_id)
    citations=[]
    for citation_id in unique_ids:
        citations.append(source_map[citation_id].copy())
    return {
        "status":parsed.status,
        "answer":parsed.answer,
        "citations":citations,
    }



if __name__=="__main__":
    bad_result = {
        "status": "answered",
        "answer": "这是一条引用校验测试。",
        "citation_ids": [999],
    }
    try:
        ModelAnswer.model_validate(bad_result)
    except ValidationError as exc:
        print("具体字段错误：")
        print(exc)
    else:
        print("字段校验通过")

        try:
            validate_answer(bad_result,{})
        except RuntimeError as exc:
            print("引用检查：",exc)
        else:
            raise AssertionError("不存在的引用编号没有被拒绝")