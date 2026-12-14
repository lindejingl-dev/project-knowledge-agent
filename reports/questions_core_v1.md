# 核心版15道调试与功能回归问题

固定当前10份资料、400/80切块与Top-K=3。全部实际结果待本机执行；本集不作为独立留出集。

## 问题、预期与依据

| 编号 | 类型 | 问题 | 预期状态 | 预期事实 | 标注文本块 |
| --- | --- | --- | --- | --- | --- |
| Q01 | answerable | 如何查看当前Python进程使用的解释器路径？ | answered | 使用python -c "import sys; print(sys.executable)"查看路径。 | environment_setup.md / 块5 |
| Q02 | answerable | 问答记录保存在哪个数据库、哪张表？表里有哪些字段？ | answered | 项目根目录下data/app.db，表名records。；字段为id、question、answer、status、citations_json。 | record_storage.md / 块13 |
| Q03 | answerable | 项目用了哪个Embedding模型和FAISS索引？向量维度、归一化和矩阵类型是什么？ | answered | BAAI/bge-small-zh-v1.5、512维、IndexFlatIP。；向量归一化，矩阵为float32、连续内存。 | retrieval_pipeline.md / 块16 |
| Q04 | answerable | 问题字符串长度限制是多少？top_k能传true或字符串数字3吗？ | answered | 问题去掉首尾空白后1到1000个字符。；top_k要求1到10严格整数，不接受true或字符串数字。 | input_validation.md / 块7 |
| Q05 | answerable | 资料没有答案时，应返回什么业务状态和HTTP状态码？引用和问答记录怎么处理？ | answered | 业务状态no_answer，HTTP 200。；引用为空，仍可以保存问答记录；当前问题是在询问已写明的处理规则，应回答该规则。 | answer_citations.md / 块1 |
| Q06 | answerable | logs目录和app.log文件分别由什么代码创建？logging.getLogger会创建日志文件吗？ | answered | mkdir负责创建目录，FileHandler负责打开或创建日志文件。；getLogger取得日志器，不负责创建app.log。 | logging_and_debugging.md / 块9 |
| Q07 | answerable | 日志中记录13的1.26秒能作为项目平均响应时间吗？ | answered | 不能；这是2026-12-09一条本地样例记录。；不据此推算平均响应时间或性能保证。 | logging_and_debugging.md / 块10 |
| Q08 | answerable | 模拟超时测试先出现AssertionError() takes no keyword arguments，修改后又出现exception causes must derive from BaseException。这两次分别该改哪里？ | answered | 测试替身把AssertionError(request=request)改成APITimeoutError(request=request)。；main.py超时分支的from exec改成from exc。；这是本地模拟异常的开发排错。 | timeout_debugging_case.md / 块19；timeout_debugging_case.md / 块20；timeout_debugging_case.md / 块20 |
| Q09 | unanswerable | 本项目生产服务器的公网IP地址是什么？ | no_answer | 资料未提供生产公网IP，不把127.0.0.1当作公网IP。；引用为空。 | 无：当前资料没有相关事实 |
| Q10 | unanswerable | 本项目生产服务器每个月具体支付多少元租金？ | no_answer | 资料未提供生产服务器具体租金，不估算或编造金额。；引用为空。 | 无：当前资料没有相关事实 |
| Q11 | unanswerable | 本项目生产服务器具体配了几核CPU、多少GB内存？ | no_answer | 资料未提供生产服务器CPU和内存配置。；引用为空。 | 无：当前资料没有相关事实 |
| Q12 | partial | 本项目问答记录数据库的文件路径是什么？生产服务器每个月多少钱？ | partial | 已知数据库文件位于项目根目录下data/app.db。；明确服务器月租资料不足；引用只支持已知部分。 | record_storage.md / 块13 |
| Q13 | partial | 项目日志保存在哪个文件？生产服务器公网IP是多少？ | partial | 已知日志位于项目根目录下logs/app.log。；明确公网IP资料不足。 | logging_and_debugging.md / 块9 |
| Q14 | interference | 数据库列叫citations_json，读取记录接口返回的字段也叫citations_json吗？ | answered | 数据库列名为citations_json，读取后恢复列表。；接口对外返回字段为citations。 | record_storage.md / 块14 |
| Q15 | interference | 输入问题Token超限时，改大文档chunk_size就能解决吗？应该怎么处理？ | answered | 应缩短输入问题。；chunk_size控制资料文本块，不能代替问题长度检查。 | input_validation.md / 块8 |

原文节选见同目录JSON文件的gold_refs。Q08的多个节选涉及块19和20，计分时先对块编号去重。

## 网页实际结果记录

| 编号 | record_id | 实际status | 事实正确 | 引用支持事实 | 结果与问题记录 |
| --- | --- | --- | --- | --- | --- |
| Q01 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q02 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q03 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q04 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q05 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q06 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q07 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q08 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q09 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q10 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q11 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q12 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q13 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q14 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |
| Q15 | 未执行 | 未执行 | 未执行 | 未执行 | 未执行 |

页面提问时只输入问题，不附预期答案和块编号。结果措辞可不同，按事实判断。每道题独立，top_k=3、history=[]。

首次失败与修复后复查分别保留。网页引用是生成模型最终使用的资料，完整Top-3结果另见运行脚本生成的retrieval_results_v1.json。
