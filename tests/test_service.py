from src.service import RAGService


class StubStore:
    def search(self, question, top_k):
        return [
            {
                "text": "The handbook passage.",
                "metadata": {"source": "Student Handbook", "page": 7},
                "distance": 0.1,
            },
            {
                "text": "Another passage.",
                "metadata": {"source": "Student Handbook", "page": 7},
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
        "source": "Student Handbook - Page 7",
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
        "answer": "I could not find that information in the available knowledge base.",
        "source": None,
    }


def test_service_lists_multiple_source_pages():
    class MultiPageStore:
        def search(self, question, top_k):
            return [
                {"text": "first", "metadata": {"source": "Student Handbook", "page": 14}},
                {"text": "second", "metadata": {"source": "Student Handbook", "page": 9}},
            ]

    service = RAGService(MultiPageStore(), StubGenerator(), top_k=2)
    service.generator = type("Generator", (), {"answer": lambda *args: "Answer"})()

    assert service.ask("question")["source"] == "Student Handbook - Pages 9, 14"


def test_service_returns_website_source():
    class WebsiteStore:
        def search(self, question, top_k):
            return [
                {
                    "text": "ZAIO offers Fullstack AI Engineer.",
                    "metadata": {
                        "source": "Website",
                        "page": 0,
                        "url": "https://www.zaio.io/courses/",
                    },
                    "distance": 0.2,
                }
            ]

    generator = type(
        "Generator",
        (),
        {"answer": lambda self, question, passages: "ZAIO offers Fullstack AI Engineer."},
    )()
    service = RAGService(WebsiteStore(), generator, top_k=1, relevance_threshold=0.65)
    result = service.ask("What courses does ZAIO offer?")

    assert result["source"] == "https://www.zaio.io/courses/"


def test_service_refuses_passages_above_relevance_threshold():
    class IrrelevantStore:
        def search(self, question, top_k):
            return [
                {
                    "text": "Unrelated passage.",
                    "metadata": {"source": "Student Handbook", "page": 1},
                    "distance": 1.2,
                }
            ]

    class FailingGenerator:
        def answer(self, question, passages):
            raise AssertionError("Should not call the model")

    service = RAGService(IrrelevantStore(), FailingGenerator(), top_k=4)
    assert service.ask("What is the capital of Japan?") == {
        "answer": "I could not find that information in the available knowledge base.",
        "source": None,
    }


def test_service_returns_null_source_when_generator_refuses():
    class RelevantStore:
        def search(self, question, top_k):
            return [
                {
                    "text": "An excerpt that does not answer the question.",
                    "metadata": {"source": "Student Handbook", "page": 7},
                    "distance": 0.1,
                }
            ]

    class RefusingGenerator:
        def answer(self, question, passages):
            return "  I could not find that information in the available knowledge base.  "

    service = RAGService(RelevantStore(), RefusingGenerator(), top_k=1)

    assert service.ask("What is the capital of Japan?") == {
        "answer": "I could not find that information in the available knowledge base.",
        "source": None,
    }
