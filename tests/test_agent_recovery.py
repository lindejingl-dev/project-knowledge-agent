import json
from unittest.mock import Mock
from app import agent_service

def make_tool_message(arguments,call_id):
    message = Mock()
    call = Mock()
    call.id = call_id
    call.function.name="search_project_docs"
    call.function.arguments =json.dumps(
        arguments,
        ensure_ascii=False,
    )
    message.tool_calls=[call]
    message.model_dump.return_value = {
        "role":"assistant",
        "tool_calls":[
            {
                "id":call_id,
                "type":"function",
                "function":{
                    "name":call.function.name,
                    "arguments":call.function.arguments,
                }
            }
        ]
    }
    return message

def test_recovery_success(monkeypatch):

    bad_message = make_tool_message(
        {
            "query": "数据库保存在哪里？",
            "tok_k": 3,
        },
        "call_1",
    )

    good_message = make_tool_message(
        {
            "query": "数据库保存在哪里？",
            "top_k": 3,
        },
        "call_2",
    )

    final_message = Mock()
    final_message.tool_calls = None
    final_message.content = json.dumps({
        "status": "no_answer",
        "answer": "当前资料不足。",
        "evidence_ids": [],
        "missing_info": [],
    })

    responses = iter([
        bad_message,
        good_message,
        final_message,
    ])

    def fake_request(client, messages):
        return next(responses)

    monkeypatch.setattr(
        agent_service,
        "request_agent_step",
        fake_request,
    )

    result = agent_service.run_agent(
        client=None,
        question="数据库保存在哪里？",
        doc_resources={"chunks": []},
        case_resources={"chunks": []},
    )

    assert result["recovery_count"] == 1
    assert result["tool_call_count"] == 1
    assert result["model_steps"] == 3
    assert result["stop_reason"] == "final_message"

    assert result["trace"][0]["executed"] is False
    assert result["trace"][1]["executed"] is True

def test_recovery_limit(monkeypatch):

    bad_message_1 = make_tool_message(
        {
            "query": "数据库保存在哪里？",
            "tok_k": 3,
        },
        "call_1",
    )

    bad_message_2 = make_tool_message(
        {
            "query": "数据库保存在哪里？",
            "top_k": 100,
        },
        "call_2",
    )

    responses = iter([
        bad_message_1,
        bad_message_2,
    ])

    def fake_request(client, messages):
        return next(responses)

    monkeypatch.setattr(
        agent_service,
        "request_agent_step",
        fake_request,
    )

    result = agent_service.run_agent(
        client=None,
        question="数据库保存在哪里？",
        doc_resources={"chunks": []},
        case_resources={"chunks": []},
    )

    assert result["recovery_count"] == 1
    assert result["tool_call_count"] == 0
    assert result["model_steps"] == 2
    assert result["stop_reason"] == "recovery_limit"
    assert result["status"] == "no_answer"
    assert result["citations"] == []
