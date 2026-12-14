# 问答记录保存与读取

问答记录当前保存在项目根目录下的 data/app.db。SQLite表名为records，字段为：id、question、answer、status、citations_json。

id为INTEGER PRIMARY KEY，由数据库生成记录编号。question、answer、status、citations_json为非空TEXT字段。

保存顺序为：完成回答结构及引用校验，使用参数化SQL写入，提交成功后取得record_id，再返回正常响应。引用列表通过json.dumps(..., ensure_ascii=False)保存到citations_json。

读取时按记录编号查询，json.loads将citations_json恢复为列表；对外返回的字段名为citations。数据库列名citations_json与接口字段名citations不同。

answered、partial、no_answer都可保存；no_answer保存的引用为空列表。模型超时、上游429/503或非法引用的失败请求不应新增问答记录，这些情况已由临时数据库测试验证。

GET /records/{record_id}返回保存时的问题、回答、状态及引用正文。记录编号与问答响应中的record_id对应，缺失编号返回404。

问答记录是当时生成结果和引用的快照，不自动成为经过核对的故障案例。未来故障案例需要单独整理来源与验证结果。
