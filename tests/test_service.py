from src.service import RAGService


class StubStore:
    def search(self, question, top_k):
        return [
            {
                "text": "The handbook passage.",
                "metadata": {"source": "handbook.pdf", "page": 7},
                "distance": 0.1,
            },
            {
                "text": "Another passage.",
                "metadata": {"source": "handbook.pdf", "page": 7},
                "distance": 0.2,
            },
        ]


class StubGenerator:
    def answer(self, question, passages):
        assert question == "How does this work?"
        assert len(passages) == 2
        return "It works as described."


def test_service_returns_answer_and_deduplicated_source_pages():
    service = RAGService(StubStore(), StubGenerator(), top_k=2)

    result = service.ask("How does this work?")

    assert result == {
        "answer": "It works as described.",
        "source": "Page 7",
    }


def test_service_handles_no_retrieved_passages_without_calling_llm():
    class EmptyStore:
        def search(self, question, top_k):
            return []

    class FailingGenerator:
        def answer(self, question, passages):
            raise AssertionError("Should not be called for no results")

    service = RAGService(EmptyStore(), FailingGenerator(), top_k=4)

    assert service.ask("unknown") == {
        "answer": "The handbook does not contain information relevant to this question.",
        "source": "Not found in the handbook",
    }


def test_service_lists_multiple_source_pages():
    class MultiPageStore:
        def search(self, question, top_k):
            return [
                {"text": "first", "metadata": {"source": "handbook.pdf", "page": 14}},
                {"text": "second", "metadata": {"source": "handbook.pdf", "page": 9}},
            ]

    service = RAGService(MultiPageStore(), StubGenerator(), top_k=2)
    service.generator = type("Generator", (), {"answer": lambda *args: "Answer"})()

    assert service.ask("question")["source"] == "Pages 9, 14"
