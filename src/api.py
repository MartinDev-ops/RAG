import logging
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

from src.config import get_settings
from src.service import RAGService

logger = logging.getLogger(__name__)


class AskRequest(BaseModel):
    question: str

    @field_validator("question")
    def question_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Question must not be empty.")
        return value


@lru_cache(maxsize=1)
def get_service() -> RAGService:
    return RAGService.from_settings(get_settings())


def create_app(service: Any = None) -> FastAPI:
    app = FastAPI(title="Bootcamp Handbook RAG API", version="1.0.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/ask")
    def ask(request: AskRequest) -> dict[str, Any]:
        try:
            assistant = service if service is not None else get_service()
            return assistant.ask(request.question)
        except Exception as exc:
            logger.exception("Handbook question failed")
            raise HTTPException(
                status_code=503,
                detail="The handbook assistant is temporarily unavailable.",
            ) from exc

    return app


app = create_app()
