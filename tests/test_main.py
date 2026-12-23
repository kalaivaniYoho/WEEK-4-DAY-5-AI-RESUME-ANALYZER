import json
from types import SimpleNamespace

from fastapi.testclient import TestClient
import app.main as module

client = TestClient(module.app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_analyze_success(monkeypatch):
    monkeypatch.setattr(module, "call_llm", lambda *args: {
        "candidate_name": "Arun Kumar",
        "score": 80,
        "matched_skills": ["Python"],
        "missing_skills": ["Docker"],
        "reasoning": "Python matched.",
        "token_usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        "estimated_cost_usd": 0
    })
    response = client.post(
        "/analyze",
        files={"resume": ("resume.txt", b"Python developer", "text/plain")},
        data={"job_description": "Python and Docker"}
    )
    assert response.status_code == 200
    assert response.json()["score"] == 80


def test_empty_file():
    response = client.post(
        "/analyze",
        files={"resume": ("empty.txt", b"", "text/plain")},
        data={"job_description": "Python"}
    )
    assert response.status_code == 400


def test_wrong_file_type():
    response = client.post(
        "/analyze",
        files={"resume": ("resume.docx", b"data", "application/octet-stream")},
        data={"job_description": "Python"}
    )
    assert response.status_code == 415


def test_large_file():
    response = client.post(
        "/analyze",
        files={"resume": ("large.txt", b"a" * (5 * 1024 * 1024 + 1), "text/plain")},
        data={"job_description": "Python"}
    )
    assert response.status_code == 413


def test_llm_failure(monkeypatch):
    def fail(*args):
        raise RuntimeError("LLM unavailable")

    monkeypatch.setattr(module, "call_llm", fail)
    response = client.post(
        "/analyze",
        files={"resume": ("resume.txt", b"Python developer", "text/plain")},
        data={"job_description": "Python"}
    )
    assert response.status_code == 502
    assert "try again" in response.json()["detail"]


def test_invalid_json_then_valid(monkeypatch):
    class FakeCompletions:
        def __init__(self):
            self.calls = 0

        def create(self, **kwargs):
            self.calls += 1
            content = "not json" if self.calls == 1 else json.dumps({
                "candidate_name": "Arun Kumar",
                "score": 80,
                "matched_skills": ["Python"],
                "missing_skills": [],
                "reasoning": "Python matched."
            })
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
                usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5)
            )

    class FakeClient:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "test-model")
    monkeypatch.setattr(module, "OpenAI", FakeClient)

    result = module.call_llm("Python developer", "Python job")
    assert result["candidate_name"] == "Arun Kumar"
    assert result["token_usage"]["total_tokens"] == 15
