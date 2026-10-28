from typing import Any

from src.answering import AnswerGenerator
from src.config import Settings
from src.vector_store import HandbookStore


class RAGService:
    def __init__(self, store: HandbookStore, generator: AnswerGenerator, top_k: int):
        self.store = store
        self.generator = generator
        self.top_k = top_k

    @classmethod
    def from_settings(cls, settings: Settings) -> "RAGService":
        return cls(
            store=HandbookStore.from_settings(settings),
            generator=AnswerGenerator.from_settings(settings),
            top_k=settings.top_k,
        )

    def ask(self, question: str) -> dict[str, Any]:
        passages = self.store.search(question, self.top_k)
        if not passages:
            return {
                "answer": "The handbook does not contain information relevant to this question.",
                "source": "Not found in the handbook",
            }
        answer = self.generator.answer(question, passages)
        pages = sorted({passage["metadata"]["page"] for passage in passages})
        page_label = "Page" if len(pages) == 1 else "Pages"
        source = "{} {}".format(page_label, ", ".join(str(page) for page in pages))
        return {"answer": answer, "source": source}
