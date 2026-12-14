# 知识库资料依据与整理记录

整理日期：2026-12-09。
资料快照标签：core-docs-v1-2026-12-09。此标签由本次整理人工指定，不代表已经创建的Git提交或发布版本。

本批资料依据协作中已经提供的模块代码，以及用户返回的本机输出、接口和页面截图整理。程序规则与具体运行证据分别说明。此处的整理和静态检查不代表资料包已在用户本机导入并重新运行。

## E01：环境说明

原有environment_setup.md记录了项目位置、虚拟环境创建和实际解释器检查结果：

```text
E:\python学习\项目\software_project_assistant\.venv\Scripts\python.exe
```

本包不替换这份现有文档；来源清单保留其原有登记。

## E02：HTTP接口、输入和页面

来源代码为app/main.py、app/schemas.py、web/demo.html；用户已展示的运行证据包括：

- GET /health返回200、status=ok、chunk_count=2。这是扩充资料之前的块数。
- GET /records/999返回404和“记录不存在”。
- POST /rag/ask正常问题返回200、answered、记录8及两条引用；GET /records/8回读一致。
- 非法top_k=true与非空history分别返回422。
- 记录9为partial；记录10为no_answer且引用为空；均返回200。
- 网页真实提问成功，记录11可从页面链接读取；两条引用可以展开。

后续15项pytest结果还验证了所列请求边界。用户当前页面路径为web/demo.html，来源大纲里的static/demo.html是目录建议，交付说明应与实际使用路径一致。

## E03：读取、切块和检索

来源代码为app/document_processing.py、app/retrieval.py、app/rag_service.py，以及用户返回的读取、编码和检索输出：

- 原始资料1份，400/80时得到2块。
- 文档向量矩阵(2, 512)，float32、连续内存，向量长度约1。
- FAISS索引维度512，向量数量2。
- 解释器问题检索分数曾为0.649与0.5312，排名第一的块没有完整命令，第二块包含命令。
- 切块改为300/80后得到3块，首条分数0.6575仍未包含完整命令。

这些是原单文档条件下的调试观察，不能写成扩充资料后的检索指标，也不能单凭分数升高宣称答案改善。扩充后必须重建索引并重新标注问题依据。

## E04：回答、引用和存储

来源代码为app/model_client.py、app/grounding.py、app/schemas.py、app/rag_service.py、app/record_store.py。

用户展示过三种真实模型结果与保存回读；记录11的JSON包含id、question、answer、status、citations，引用中含resource、page、chunk_id、citation_id及原文。

输入输出字段、1500字符回答限制等属于提供代码中的契约；各分支是否有实际运行证据，以测试和人工验收记录为准。当前未将未执行的数据库故障、非法JSON或其他上游异常场景登记为已通过。

## E05：日志

来源代码为app/logging_config.py及app/main.py中的日志调用。用户提供的终端/文件内容节选：

```text
2026-12-09 16:22:22,798 | INFO | app.main | 服务启动，开始准备模型和索引
2026-12-09 16:22:25,161 | INFO | app.main | 资源准备完成：chunk_count=2
2026-12-09 16:25:32,016 | INFO | app.main | 服务器关闭，资源已清理
2026-12-09 16:25:46,848 | INFO | app.main | 服务启动，开始准备模型和索引
2026-12-09 16:25:49,408 | INFO | app.main | 资源准备完成：chunk_count=2
2026-12-09 16:26:01,863 | INFO | app.main | 问答完成：record_id=13,status=answered,citations=2,elapsed=1.26s
```

只保留该单次样例的含义，没有由此推算平均耗时、吞吐量或并发能力。

## E06：自动化测试及开发排错

来源代码为tests/test_rag_errors.py；下列内容为用户在协作中提供的原始运行结果节选：

```text
TypeError: AssertionError() takes no keyword arguments
```

当时替身代码为raise AssertionError(request=request)。改成APITimeoutError后，第二次报错节选为：

```text
app\main.py:111: TypeError
TypeError: exception causes must derive from BaseException
```

当时超时分支末尾误写为“from exec”；修改为“from exc”后，用户提供：

```text
5 passed in 10.52s
```

补充边界与两种业务状态用例后，用户提供：

```text
15 passed in 10.10s
```

时间为测试进程结果，不代表真实生成模型每次调用耗时。这是本地模拟异常的开发排错，不登记为线上事故或真实网络故障。

## 本批尚未执行的项目

- 扩充资料后在用户本机重新读取、切块和启动服务。
- 使用新知识库运行完整15道真实调试问题与人工事实核对。
- 新问题集的Recall@3和HitRate@3计算。
- 集中配置与Docker/README重建验收。

后续本地代码、参数或路径变动时，先同步对应说明，再更新source_ref和project_version。reports中的运行记录不放入data/docs，以免把评估记录当作项目规则检索。
