from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    handbook_path: Path
    chroma_path: Path
    collection_name: str
    embedding_model: str
    llm_provider: str
    llm_model: str
    llm_base_url: str
    openai_api_key: str
    top_k: int
    chunk_size: int
    chunk_overlap: int
    website_url: str = "https://www.zaio.io"
    website_max_pages: int = 30
    relevance_threshold: float = 0.65


def get_settings() -> Settings:
    return Settings(
        handbook_path=Path(os.getenv("HANDBOOK_PATH", str(ROOT_DIR / "data/handbook.pdf"))),
        chroma_path=Path(os.getenv("CHROMA_PATH", str(ROOT_DIR / "chroma_db"))),
        collection_name=os.getenv("COLLECTION_NAME", "bootcamp_handbook"),
        embedding_model=os.getenv(
            "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
        ),
        llm_provider=os.getenv("LLM_PROVIDER", "ollama").lower(),
        llm_model=os.getenv("LLM_MODEL", "qwen2.5:3b"),
        llm_base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        top_k=max(1, int(os.getenv("TOP_K", "4"))),
        chunk_size=max(100, int(os.getenv("CHUNK_SIZE", "1200"))),
        chunk_overlap=max(0, int(os.getenv("CHUNK_OVERLAP", "150"))),
        website_url=os.getenv("WEBSITE_URL", "https://www.zaio.io"),
        website_max_pages=max(1, int(os.getenv("WEBSITE_MAX_PAGES", "30"))),
        relevance_threshold=float(os.getenv("RELEVANCE_THRESHOLD", "0.65")),
    )
