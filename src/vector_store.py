from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config import Settings

if TYPE_CHECKING:
    from src.ingestion import DocumentChunk


class HandbookStore:
    def __init__(self, collection: Any):
        self.collection = collection

    @classmethod
    def from_settings(cls, settings: Settings) -> "HandbookStore":
        import chromadb
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

        settings.chroma_path.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(settings.chroma_path))
        embedding_function = SentenceTransformerEmbeddingFunction(
            model_name=settings.embedding_model
        )
        collection = client.get_or_create_collection(
            name=settings.collection_name,
            embedding_function=embedding_function,
            metadata={"hnsw:space": "cosine"},
        )
        return cls(collection)

    def upsert(self, chunks: list[DocumentChunk]) -> None:
        if not chunks:
            return
        self.collection.upsert(
            ids=[chunk.id for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            metadatas=[
                {
                    "source": chunk.source,
                    "page": chunk.page if chunk.page is not None else 0,
                    "url": chunk.url or "",
                }
                for chunk in chunks
            ],
        )

    def delete_source(self, source: str) -> None:
        if not hasattr(self.collection, "get") or not hasattr(self.collection, "delete"):
            return
        existing = self.collection.get(where={"source": source}, include=[])
        ids = existing.get("ids", [])
        if ids:
            self.collection.delete(ids=ids)

    def search(self, question: str, top_k: int) -> list[dict[str, Any]]:
        result = self.collection.query(
            query_texts=[question],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        return [
            {"text": text, "metadata": metadata, "distance": distance}
            for text, metadata, distance in zip(documents, metadatas, distances)
        ]
