from typing import Any

from src.answering import NOT_FOUND_ANSWER, AnswerGenerator
from src.config import Settings
from src.vector_store import HandbookStore


class RAGService:
    def __init__(
        self,
        store: HandbookStore,
        generator: AnswerGenerator,
        top_k: int,
        relevance_threshold: float = 0.65,
    ):
        self.store = store
        self.generator = generator
        self.top_k = top_k
        self.relevance_threshold = relevance_threshold

    @classmethod
    def from_settings(cls, settings: Settings) -> "RAGService":
        return cls(
            store=HandbookStore.from_settings(settings),
            generator=AnswerGenerator.from_settings(settings),
            top_k=settings.top_k,
            relevance_threshold=settings.relevance_threshold,
        )

    def ask(self, question: str) -> dict[str, Any]:
        passages = self.store.search(question, self.top_k)
        relevant = [
            passage
            for passage in passages
            if passage.get("distance") is None
            or passage["distance"] <= self.relevance_threshold
        ]
        if not relevant:
            return {
                "answer": NOT_FOUND_ANSWER,
                "source": None,
            }
        answer = self.generator.answer(question, relevant)
        if answer.strip() == NOT_FOUND_ANSWER:
            return {"answer": NOT_FOUND_ANSWER, "source": None}

        handbook_pages = sorted({
            int(passage["metadata"]["page"])
            for passage in relevant
            if passage["metadata"].get("source") == "Student Handbook"
            and passage["metadata"].get("page")
        })
        website_urls = sorted({
            passage["metadata"]["url"]
            for passage in relevant
            if passage["metadata"].get("source") == "Website"
            and passage["metadata"].get("url")
        })

        sources = []
        if handbook_pages:
            page_label = "Page" if len(handbook_pages) == 1 else "Pages"
            sources.append(
                "Student Handbook - {} {}".format(
                    page_label, ", ".join(str(page) for page in handbook_pages)
                )
            )
        sources.extend(website_urls)
        source = "; ".join(sources) if sources else None
        return {"answer": answer, "source": source}
