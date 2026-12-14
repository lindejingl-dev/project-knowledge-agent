from app.schemas import AgentModelAnswer
def register_tool_evidence(
    tool_name: str,
    result: dict,
    evidence_registry: dict,
) -> dict:
#给每一个块注册编号方便溯源和大模型引用
    if tool_name == "search_project_docs":
        registered = []

        for item in result["result"]:
            evidence_id = None


            for existing_id, evidence in evidence_registry.items():
                if evidence["kind"] != "document":
                    continue
                #防止依据存入的和后面的重复
                if all(
                    evidence[field] == item[field]
                    for field in (
                        "resource",
                        "page",
                        "chunk_id",
                        "text",
                    )
                ):
                    #告诉后面是重复的
                    evidence_id = existing_id
                    break

            if evidence_id is None:
                number = 1
                #循环累加编号
                while f"D{number}" in evidence_registry:
                    number += 1

                evidence_id = f"D{number}"

                evidence_registry[evidence_id] = {
                    "evidence_id": evidence_id,
                    "kind": "document",
                    "resource": item["resource"],
                    "page": item["page"],
                    "chunk_id": item["chunk_id"],
                    "text": item["text"],
                    "source_ref": item.get(
                        "source_ref",
                        item["resource"],
                    ),
                    "project_version": item.get(
                        "project_version",
                        "未知",
                    ),
                }

            registered.append({
                **item,
                "evidence_id": evidence_id,
            })

        return {
            **result,
            "result": registered,
        }

    if (
        tool_name == "get_incident_cases"
        and result["status"] == "found"
    ):
        case = result["case"]
        evidence_id = f"C{case['id']}"

        text = (
            f"标题：{case['title']}\n"
            f"症状：{case['symptom']}\n"
            f"环境：{case['environment']}\n"
            f"原因：{case['cause']}\n"
            f"处理：{case['resolution']}\n"
            f"验证：{case['verification']}"
        )

        evidence_registry[evidence_id] = {
            "evidence_id": evidence_id,
            "kind": "case",
            "case_id": case["id"], 
            "case_kind": case["case_kind"],
            "source_ref": case["source_ref"],
            "project_version": case["project_version"],
            "text": text,
        }

    return result
class EvidenceConflictError(RuntimeError):
    pass
def validate_agent_answer(
        data:dict,
        evidence_registry:dict,
)->dict:
    try:
        result = AgentModelAnswer.model_validate(data)
    except ValueError as e:
        raise RuntimeError("Agent回答结构不符合要求") from e
    if result.status in {"answered","partial"}:
        if not result.evidence_ids:
            raise RuntimeError("有依据的回答必须提供引用编号")
    if result.status in {"no_answer", "needs_clarification"}:
        if result.evidence_ids:
            raise EvidenceConflictError(
                "无答案或请求补充时，引用必须为空"
            )
    if result.status == "needs_clarification":
        if not result.missing_info:
            raise RuntimeError("请求补充时必须说明缺少什么信息")
    for item in result.missing_info:
        if not item.strip() or len(item)>2000:
            raise RuntimeError("待补充信息必须是1到2000字符的文本")
    citations=[]
    seen_ids = set()
    for evidence_id in result.evidence_ids:
        if evidence_id not in evidence_registry:
            raise RuntimeError(
                f"引用了本次任务不存在的依据:{evidence_id}"
            )
        if evidence_id in seen_ids:
            continue
        seen_ids.add(evidence_id)
        citations.append(
            dict(evidence_registry[evidence_id])
        )
    return {
        "status": result.status,
        "answer": result.answer,
        "citations": citations,
        "missing_info": result.missing_info,
    }