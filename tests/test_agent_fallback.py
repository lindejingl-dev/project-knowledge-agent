import json
from types import SimpleNamespace

import pytest

from app import agent_service


@pytest.mark.parametrize(
    "status",
    ["needs_clarification", "no_answer"],
)
def test_evidence_conflict_fallback(monkeypatch, status):
    original_answer = "这条不合规回答不应该展示给用户。"

    # 故意制造冲突
    # 这两种状态要求引用为空，这里却提供引用编号
    bad_answer = {
        "status": status,
        "answer": original_answer,
        "evidence_ids": ["D999"],
        "missing_info": (
            ["完整报错信息"]
            if status == "needs_clarification"
            else []
        ),
    }

    request_count = 0

    def fake_request(client, messages):
        nonlocal request_count
        request_count += 1

        return SimpleNamespace(
            tool_calls=None,
            content=json.dumps(
                bad_answer,
                ensure_ascii=False,
            ),
        )

    monkeypatch.setattr(
        agent_service,
        "request_agent_step",
        fake_request,
    )

    result = agent_service.run_agent(
        client=None,
        question="我的项目运行出错了，应该怎么修复？",
        doc_resources={"chunks": []},
        case_resources={"chunks": []},
    )

    # 应保留状态，替换整条不合规回答，并清空引用
    assert result["status"] == status
    assert result["answer"] != original_answer
    assert result["citations"] == []

    expected_answer = (
        "目前无法确定具体原因，请补充相关排查信息。"
        if status == "needs_clarification"
        else "现有资料不足，无法给出可靠回答。"
    )
    assert result["answer"] == expected_answer

    if status == "needs_clarification":
        assert result["missing_info"]
    else:
        assert result["missing_info"] == []

    # 兜底不应额外调用模型或执行工具
    assert request_count == 1
    assert result["tool_call_count"] == 0