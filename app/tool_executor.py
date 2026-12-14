import json
from app.schemas import SearchArgs,CaseDetailArgs
from app.agent_tools import (
    search_project_docs,
    search_incident_cases,
    get_incident_case
)
from app import config
from app.rag_service import prepare_rag
from app.incident_retrieval import prepare_case_index
from app.agent_grounding import register_tool_evidence
from app.agent_grounding import validate_agent_answer

TOOL_ARG_MODELS = {
    "search_project_docs":SearchArgs,
    "search_incident_cases":SearchArgs,
    "get_incident_cases":CaseDetailArgs,
}

def parse_tool_arguments(
        tool_name:str,
        arguments_json:str
)->dict:
    if tool_name not in TOOL_ARG_MODELS:
        raise ValueError(f"未知工具：{tool_name}")
    if not isinstance(arguments_json,str):
        raise ValueError("工具参数必须是JSON字符串")

    try:
        arguments = json.loads(arguments_json)
    except json.JSONDecodeError as exc:
        raise ValueError("工具参数不是合法JSON") from exc
    if not isinstance(arguments,dict):
        raise ValueError("工具参数的最外层必须是对象")
    argument_model = TOOL_ARG_MODELS[tool_name]
    validated = argument_model.model_validate(arguments)
    return validated.model_dump()

def execute_tool(
        tool_name:str,
        arguments_json:str,
        doc_resources:dict,
        case_resources:dict,
        allowed_case_ids:set[int],
        evidence_registry:dict
)->dict:
    if tool_name not in TOOL_ARG_MODELS:
        return {
            "executed":False,
            "result":{
                "status":"error",
                "error_type":"unknown_tool",
                "message":f"未知工具{tool_name}"
            }
        }
    try:
        arguments = parse_tool_arguments(
            tool_name,
            arguments_json
        )
    except ValueError as exc:
        return {
            "executed":False,
            "result":{
                "status":"error",
                "error_type":"invalid_argument",
                "message":str(exc)
            }
        }
    if tool_name == "search_project_docs":
        result = search_project_docs(
            resources=doc_resources,
            **arguments,
        )
    elif tool_name == "search_incident_cases":
        result = search_incident_cases(
            resources=case_resources,
            **arguments,
        )
        for candidate in result["result"]:
            allowed_case_ids.add(candidate["case_id"])
    else:
        case_id = arguments["case_id"]
        if case_id not in allowed_case_ids:
            return {
                "executed":False,
                "result":{
                    "status":"error",
                    "error_type":"case_id_not_allowed",
                    "message":(
                        "案例编号必须来自用户明确提供,"
                        "或本次实际案例搜索结果"
                    )
                }
            }
        result = get_incident_case(
            case_id=case_id,
        )
    result = register_tool_evidence(
        tool_name=tool_name,
        result=result,
        evidence_registry=evidence_registry,
    )
    return {
        "executed":True,
        "result":result
    }

def main():
   print("开始准备资源")
   doc_resources = prepare_rag(config.DOCS_DIR)
   case_resource = prepare_case_index(
       doc_resources["model"]
   )
   allowed_case_ids = set()
   evidence_registry = {}
   search_result = execute_tool(
       tool_name="search_incident_cases",
       arguments_json=json.dumps({
           "query":"案例回读不一致，结果是sqlite3.Row",
            "top_k": 1,
       }),
       doc_resources=doc_resources,
       case_resources=case_resource,
       allowed_case_ids=allowed_case_ids,
       evidence_registry=evidence_registry
   )
   print("\n搜索工具是否执行：",search_result["executed"])
   print("仅搜索案例后的依据编号：",
         list(evidence_registry))
   print("允许读取的案例编号：",sorted(allowed_case_ids))
   for candidate in search_result["result"]["result"]:
       detail_result = execute_tool(
           tool_name="get_incident_cases",
           arguments_json=json.dumps({
               "case_id":candidate["case_id"],
           }),
           doc_resources=doc_resources,
           case_resources=case_resource,
           allowed_case_ids=allowed_case_ids,
           evidence_registry=evidence_registry
       )
       detail = detail_result["result"]
       print("\n详情工具是否执行：",detail_result["executed"])
       print("详情状态：",detail["status"])

       if detail["status"] == "found":
           print("详情依据编号：",detail["evidence_id"])
   invalid_result = execute_tool(
       tool_name="get_incident_cases",
       arguments_json='{"case_id":true}',
       doc_resources=doc_resources,
       case_resources=case_resource,
       allowed_case_ids=allowed_case_ids,
       evidence_registry=evidence_registry
   )
   print("\n非法参数是否执行:", invalid_result["executed"])
   print("错误类别：", invalid_result["result"]["error_type"])
##
   print(
       "\n读取案例详情后的依据编号：",
       list(evidence_registry),
   )

   doc_result = execute_tool(
       tool_name="search_project_docs",
       arguments_json=json.dumps({
           "query": "问答记录保存在什么数据库文件？",
           "top_k": 2,
       }),
       doc_resources=doc_resources,
       case_resources=case_resource,
       allowed_case_ids=allowed_case_ids,
       evidence_registry=evidence_registry,
   )

   print("\n文档工具是否执行：", doc_result["executed"])

   for item in doc_result["result"]["result"]:
       print(
           "文档依据：",
           item["evidence_id"],
           item["resource"],
           item["chunk_id"],
       )

   print(
       "\n本次任务全部依据编号：",
       list(evidence_registry),
   )
   examples = [
       {
           "status": "answered",
           "answer": (
               "案例2的回读比较失败，是因为直接返回了"
               "sqlite3.Row，应改为返回dict(row)。"
           ),
           "evidence_ids": ["C2"],
           "missing_info": [],
       },
       {
           "status": "answered",
           "answer": "这是一条非法引用检查。",
           "evidence_ids": ["C999"],
           "missing_info": [],
       },
       {
           "status": "needs_clarification",
           "answer": "请补充报错信息。",
           "evidence_ids": [],
           "missing_info": [],
       },
       {
           "status": "needs_clarification",
           "answer": "请提供接口状态码和完整报错。",
           "evidence_ids": [],
           "missing_info": [
               "接口返回的HTTP状态码",
               "完整报错信息",
           ],
       },
   ]
   print("\n检查agent最终回答")

   for number,data in enumerate(examples,start=1):
       print("\n检查编号:",number)
       try:
           validated = validate_agent_answer(
               data=data,
               evidence_registry=evidence_registry,
           )
       except RuntimeError as e:
           print("拒绝回答：",e)
       else:
           print("校验通过：",validated["status"])
           print("引用数量:",len(validated["citations"]))

if __name__ == "__main__":
    main()