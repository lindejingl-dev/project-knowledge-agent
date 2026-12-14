import json
from app.schemas import CaseDetailArgs,SearchArgs

TOOLS = [
    {
        "type":"function",
        "function":{
            "name":"search_project_docs",
            "description":(
                "搜索项目文档，查询接口，配置，存储和运行规则。"
                "返回实际文档片段。"
                "query为检索问题，top_k为1到3的整数，默认3"
            ),
            "parameters":SearchArgs.model_json_schema()
        }
    },{
        "type":"function",
        "function":{
            "name":"search_incident_cases",
            "description":(
                "根据故障症状和环境搜索已核对案例。"
                "返回候选案例编号和摘要。"
                "摘要不能作为完整原因或解决步骤的依据，"
                "需要继续调用get_incident_cases读取详情。"
                "query为检索问题，tok_k为1到3的整数，默认3."
            ),
            "parameters":SearchArgs.model_json_schema()
        }
    },
    {
        "type":"function",
        "function":{
            "name":"get_incident_cases",
            "description":(
                "按案例编号读取已核对的故障详情，"
                "包括原因、处理、验证、出处和适用版本。"
                "编号应来自用户明确提供或本次案例搜索结果。"
                "不存在或未核对时返回not_found。"
                "相似案例不代表当前故障原因相同。"
            ),
            "parameters":CaseDetailArgs.model_json_schema()
        }
    }
]


def main():
    print("工具数量：",len(TOOLS))
    for tool in TOOLS:
        function = tool["function"]
        print("\n工具名称:",function["name"])
        print("用途：",function["description"])
        print("参数规则：")

        print(
            json.dumps(
                function["parameters"],
                ensure_ascii=False,
                indent=2,
            )
        )

if __name__ == "__main__":
    main()