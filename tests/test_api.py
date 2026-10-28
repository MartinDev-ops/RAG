from fastapi.testclient import TestClient

from src.api import create_app


class StubService:
    def ask(self, question):
        return {
            "answer": "The handbook says this is the answer.",
            "source": "Page 4",
        }


def test_ask_returns_answer_and_sources():
    client = TestClient(create_app(StubService()))
    response = client.post("/ask", json={"question": " What is the answer? "})

    assert response.status_code == 200
    assert response.json()["answer"] == "The handbook says this is the answer."
    assert response.json()["source"] == "Page 4"


def test_ask_rejects_blank_question():
    client = TestClient(create_app(StubService()))

    response = client.post("/ask", json={"question": "   "})

    assert response.status_code == 422


def test_ask_rejects_missing_or_non_string_question():
    client = TestClient(create_app(StubService()))

    assert client.post("/ask", json={}).status_code == 422
    assert client.post("/ask", json={"question": 12}).status_code == 422


def test_ask_reports_service_failure_without_internal_details():
    class BrokenService:
        def ask(self, question):
            raise RuntimeError("private provider details")

    client = TestClient(create_app(BrokenService()))
    response = client.post("/ask", json={"question": "test"})

    assert response.status_code == 503
    assert "private provider details" not in response.text
