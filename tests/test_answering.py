from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.answering import AnswerGenerator
from src.config import Settings


class StubCompletions:
    def __init__(self):
        self.request = None

    def create(self, **kwargs):
        self.request = kwargs
        message = SimpleNamespace(content="Answer with a page citation.")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_answer_generator_sends_question_and_source_passages_to_model():
    completions = StubCompletions()
    generator = AnswerGenerator(
        client=SimpleNamespace(
            chat=SimpleNamespace(completions=completions)
        ),
        model="test-model",
    )
    passages = [
        {
            "text": "The handbook excerpt.",
            "metadata": {"source": "handbook.pdf", "page": 8},
        }
    ]

    answer = generator.answer("What does the handbook say?", passages)

    assert answer == "Answer with a page citation."
    user_message = completions.request["messages"][1]["content"]
    assert "What does the handbook say?" in user_message
    assert "Student Handbook - Page 8" in user_message
    assert "The handbook excerpt." in user_message


def test_duration_answer_is_prompted_to_report_handbook_conflict():
    completions = StubCompletions()
    generator = AnswerGenerator(
        client=SimpleNamespace(chat=SimpleNamespace(completions=completions)),
        model="test-model",
    )
    passages = [
        {
            "text": "The bootcamp is scheduled to run for 7 months.",
            "metadata": {"source": "handbook.pdf", "page": 7},
        },
        {
            "text": "Complete the bootcamp in 7 . 5 months.",
            "metadata": {"source": "handbook.pdf", "page": 8},
        },
    ]

    generator.answer("How long is the bootcamp?", passages)

    system_message = completions.request["messages"][0]["content"]
    assert "page 7 says 7 months" in system_message
    assert "page 8 says 7.5 months" in system_message


def test_factory_uses_local_ollama_endpoint_without_openai_key():
    settings = Settings(
        handbook_path=Path("handbook.pdf"),
        chroma_path=Path("chroma_db"),
        collection_name="handbook",
        embedding_model="embedding-model",
        llm_provider="ollama",
        llm_model="qwen2.5:3b",
        llm_base_url="",
        openai_api_key="",
        top_k=4,
        chunk_size=1200,
        chunk_overlap=150,
    )
    with patch("openai.OpenAI") as openai_client:
        AnswerGenerator.from_settings(settings)

    assert openai_client.call_args.kwargs == {
        "api_key": "ollama",
        "base_url": "http://localhost:11434/v1",
    }
