import sqlite3
from contextlib import contextmanager
import httpx
import pytest
from fastapi.testclient import TestClient
from openai import APIStatusError,APITimeoutError


from app import main,rag_service,record_store

BODY = {
    "question":"本项目虚拟环境目录叫什么？",
    "top_k":3,
    "history":[]
}
class FakeModel:
    max_seq_length = 512
    def tokenizer(self,text,truncation=False):
        return {"input_ids":[1,2,3]}

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(
        record_store,
        "DB_PATH",
        tmp_path/"test_records.db"
    )
    record_store.init_db()
    chunk = {
        "text":"本项目虚拟环境目录名为.venv。",
        "resource":"test_environment.md",
        "page":None,
        "chunk_id":1
    }
    def fake_prepare_rag(docs_dir):
        return {
            "model":FakeModel(),
            "index":None,
            "chunks":[chunk.copy()],
        }
    @contextmanager
    def fake_create_client():
        yield object()
    def fake_search_document(**kwargs):
        return [{**chunk,"score":1.0}]
    def fake_request_answer(client,question,content):
        return {
            "status":"answered",
            "answer":"本项目虚拟环境目录名为 .venv。",
            "citation_ids":[1]
        }
    monkeypatch.setattr(
        main,
        "prepare_rag",
        fake_prepare_rag
    )
    monkeypatch.setattr(
        main,
        "create_client",
        fake_create_client
    )
    monkeypatch.setattr(
        main,
        "setup_logging",
        lambda log_dir:None
    )
    monkeypatch.setattr(
        main,
        "prepare_case_index",
        lambda model: {"chunks": []},
    )
    monkeypatch.setattr(
        rag_service,
        "search_documents",
        fake_search_document
    )
    monkeypatch.setattr(
        rag_service,
        "request_answer",
        fake_request_answer
    )
    with TestClient(main.app) as client:
        yield client
def assert_no_records():
    conn = sqlite3.connect(record_store.DB_PATH)
    try:
        count = conn.execute(
            "select count(*) from records"
        ).fetchone()[0]
    finally:
        conn.close()
    assert count == 0

def test_success_save_and_readback(client):
    response = client.post(
        "/rag/ask",
        json=BODY
    )
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "answered"


    assert (
        result["citations"][0]["resource"]
        == "test_environment.md"
    )
    save = client.get(
        f'/records/{result["record_id"]}'
    )
    assert save.status_code == 200
    record = save.json()
    assert record["question"] == BODY["question"]
    assert record["answer"] == result["answer"]
    assert result["history"] == [
        {
            "role": "user",
            "content": record["question"],
        },
        {
            "role": "assistant",
            "content": result["answer"],
        },
    ]
    assert record["status"] == result["status"]
    assert record["citations"] == result["citations"]

def test_model_timeout(client,monkeypatch):
    def fake_timeout(client,question,content):
        request = httpx.Request(
            "POST",
            "https://example.test/model"
        )
        raise APITimeoutError(request=request)
    monkeypatch.setattr(
        rag_service,
        "request_answer",
        fake_timeout
    )
    response = client.post(
        "/rag/ask",
        json=BODY
    )
    assert response.status_code == 504
    assert isinstance(response.json()["detail"],str)
    assert_no_records()

@pytest.mark.parametrize("upstream_status",[429,503])
def test_upstream_unavailable(client,monkeypatch,upstream_status):
    def fake_unavailable(client,question,content):
        request = httpx.Request(
            "POST",
            "https://example.test/model"
        )
        response = httpx.Response(
            upstream_status,
            request=request
        )
        raise APIStatusError(
            "模拟上游服务器不可用",
            response=response,
            body=None
        )
    monkeypatch.setattr(
        rag_service,
        "request_answer",
        fake_unavailable
    )
    response = client.post(
        "/rag/ask",
        json=BODY
    )
    assert response.status_code == 503
    assert isinstance(response.json()["detail"],str)
    assert_no_records()

def test_invalid_citation(client,monkeypatch):
    def fake_bad_citation(client,question,content):
        return {
            "status":"answered",
            "answer":"这是一条带错误引用的回答",
            "citation_ids":[999]
        }
    monkeypatch.setattr(
        rag_service,
        "request_answer",
        fake_bad_citation
    )
    response = client.post(
        "/rag/ask",
        json=BODY
    )
    assert response.status_code == 500
    assert isinstance(response.json()["detail"],str)
    assert_no_records()

@pytest.mark.parametrize(
    "changes",
    [
        {"question": "   "},
        {"question": "问" * 1001},
        {"top_k": 0},
        {"top_k": 11},
        {"top_k": True},
        {"top_k": "3"},
        {"history": [{"role": "user", "content": "之前的问题"}]},
        {"unexpected": "不允许的额外字段"},
    ],
    ids=[
        "blank_question",
        "question_too_long",
        "top_k_too_small",
        "top_k_too_large",
        "top_k_bool",
        "top_k_string",
        "incomplete_history",
        "extra_field",
    ],
)
def test_invalid_request(client, monkeypatch, changes):
    def forbidden_call(*args, **kwargs):
        pytest.fail("非法请求不应进入检索或模型调用")

    monkeypatch.setattr(
        rag_service,
        "search_documents",
        forbidden_call,
    )

    monkeypatch.setattr(
        rag_service,
        "request_answer",
        forbidden_call,
    )

    body = {**BODY, **changes}

    response = client.post(
        "/rag/ask",
        json=body,
    )

    assert response.status_code == 422
    assert "detail" in response.json()

    assert_no_records()


@pytest.mark.parametrize(
    "status,citation_ids",
    [
        ("partial", [1]),
        ("no_answer", []),
    ],
)
def test_other_answer_states(
    client,
    monkeypatch,
    status,
    citation_ids,
):
    def fake_answer(client, question, context):
        return {
            "status": status,
            "answer": (
                "虚拟环境目录名为 .venv；资料未提供服务器费用。"
                if status == "partial"
                else "资料不足，无法回答。"
            ),
            "citation_ids": citation_ids,
        }

    monkeypatch.setattr(
        rag_service,
        "request_answer",
        fake_answer,
    )

    body = {
        **BODY,
        "question": (
            "本项目虚拟环境目录叫什么？服务器每月费用是多少？"
            if status == "partial"
            else "本项目生产服务器的公网IP地址是什么？"
        ),
    }

    response = client.post(
        "/rag/ask",
        json=body,
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == status
    assert len(result["citations"]) == len(citation_ids)


    saved = client.get(
        f'/records/{result["record_id"]}'
    )

    assert saved.status_code == 200

    record = saved.json()

    assert record["question"] == body["question"]
    assert record["answer"] == result["answer"]
    assert result["history"] == [
        {
            "role": "user",
            "content":record["question"],
        },
        {
            "role": "assistant",
            "content":result["answer"],
        }
    ]
    assert record["status"] == result["status"]
    assert record["citations"] == result["citations"]