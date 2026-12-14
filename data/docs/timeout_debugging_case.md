# 开发排错记录：模拟模型超时未正确返回504

类型：本地开发中的自动化测试排错。触发由测试替身主动抛出异常，不表示真实模型服务发生过线上故障。

触发方式是在test_model_timeout中替换rag_service.request_answer，提交POST /rag/ask。预期结果为HTTP 504，临时数据库没有新增问答记录。

第一次失败：替身误写为raise AssertionError(request=request)。实际产生TypeError: AssertionError() takes no keyword arguments，被后端通用异常分支转换为500。

第一次修改：测试中改为raise APITimeoutError(request=request)，并从openai导入APITimeoutError。request对象由httpx.Request创建。

第二次失败：模型超时分支已被触发，但app/main.py中误写了“from exec”。实际产生TypeError: exception causes must derive from BaseException。

第二次修改：保持except APITimeoutError as exc，抛出HTTPException(status_code=504, ...)时使用“from exc”。exc是捕获的异常对象；exec不是这次捕获的异常。

复查结果：随后整组测试得到5 passed in 10.52s。补充参数和回答状态用例后，用户终端得到15 passed in 10.10s。原始错误与复查输出节选保存在reports/knowledge_sources_v1.md。
