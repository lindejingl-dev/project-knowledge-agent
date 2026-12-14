# 接口与本地访问说明

在已配置模型调用环境的项目根目录终端运行：

```powershell
python -m uvicorn app.main:app --reload
```

本地演示地址为 http://127.0.0.1:8000/demo；Swagger接口文档地址为 http://127.0.0.1:8000/docs。

GET /health 返回 status 与 chunk_count，分别表示服务状态和已准备的文本块数量。资料变化并重建索引后，chunk_count 可能变化。

POST /rag/ask 接受 question、top_k、history，正常业务响应包含 record_id、status、answer、citations、history。核心版正常响应的 history 始终为 []。

GET /records/{record_id} 读取已保存问答。读取成功返回 id、question、answer、status、citations；记录不存在返回404和“记录不存在”。这里的 id 对应问答响应的 record_id。

GET /demo 返回同源 HTML 页面。页面文件当前放在项目根目录下的 web/demo.html，HTML_FILE 应指向该文件。

已确认的HTTP约定：输入不合法返回422；生成模型超时返回504；已识别的上游429或503返回503；模型引用校验失败返回500。answered、partial、no_answer均属于HTTP 200的正常业务结果。
