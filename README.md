# Two-Source RAG Assistant

## Project overview.

This project is a Python Retrieval-Augmented Generation (RAG) assistant for the March 2026 Fullstack AI Engineer Bootcamp handbook and the ZAIO website. A student sends a question to `POST /ask`; the application searches both sources in one ChromaDB database and returns a grounded answer with a PDF page or website URL. Unsupported questions receive the exact not-found response.

The project includes handbook processing, ZAIO website crawling, semantic retrieval, grounded answer generation, a JSON API, automated tests, evaluation evidence, and an n8n workflow.

## How the RAG application works

1. **Load and extract:** `pypdf` extracts the handbook page by page; the website crawler retrieves relevant ZAIO pages.
2. **Clean and chunk:** Website navigation and boilerplate are removed, and both sources are split into overlapping chunks.
3. **Embed and store:** Sentence Transformers embeddings and source metadata are stored in one persistent Chroma collection.
4. **Retrieve:** The question embedding searches across both sources and rejects passages above the relevance threshold.
5. **Generate:** Ollama receives only relevant context and is instructed not to use outside knowledge.
6. **Return:** FastAPI returns the answer and `Student Handbook - Page N`, a ZAIO URL, or `null` for unsupported questions.

## Project structure

```text
data/                     Place the course handbook PDF here
src/
  api.py                  FastAPI endpoints and request validation
  answering.py            Grounded LLM answer generation
  config.py               Environment-based configuration
  ingestion.py            PDF extraction and combined indexing command
  website_ingestion.py    ZAIO crawling, cleaning, and chunking
  service.py              Retrieval and answer service
  vector_store.py         Persistent Chroma database
tests/                    Automated unit and API tests
scripts/run_evaluation.py Handbook, ZAIO, and unsupported-question evaluation
test-results.json         Question, source-page, and answer evidence
requirements.txt          Python dependencies
workflows/                n8n workflow for POST /ask
```

The handbook PDF and generated Chroma database are kept out of Git. Add the PDF locally as `data/handbook.pdf` before running ingestion. Do not commit credentials, private configuration, or course material unless you have permission to share it.

## Requirements

- Python 3.9 or newer.
- Ollama installed and running locally
- The configured Ollama model (`qwen2.5:3b`)
- The handbook PDF saved as `data/handbook.pdf`

The default setup uses a local model and does not require an OpenAI API key or API credits. ChatGPT Plus is separate from OpenAI API billing; neither is needed for this Ollama configuration.

## Set up the project

Run these commands from the repository directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
ollama pull qwen2.5:3b
```

Place the handbook at `data/handbook.pdf`. The embedding model is downloaded automatically the first time the vector store is created. Configuration such as the handbook path, embedding model, chunk size, overlap, and number of retrieved passages can be changed in `.env`.

## Process and index both knowledge sources

Run this once during setup, and again if the handbook changes:

```bash
python -m src.ingestion
```

Useful options:

```bash
python -m src.ingestion --skip-pdf
python -m src.ingestion --skip-website
python -m src.ingestion --pdf data/handbook.pdf --max-pages 30
```

The index is saved in `chroma_db/`. Repeating ingestion replaces the chunks for each source and avoids stale source records.

## Start and use the API

Start the local server:

```bash
uvicorn src.api:app --reload
```

Open the interactive API documentation at <http://127.0.0.1:8000/docs>. The health endpoint is `GET /health`.

Send a question to `POST /ask`:

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"How is the final grade calculated?"}'
```

Example response:

```json
{
  "answer": "The handbook-based answer...",
  "source": "Student Handbook - Pages 9, 14"
}
```

ZAIO results use the supporting page URL. If no relevant passage is found, the API returns:

```json
{
  "answer": "I could not find that information in the available knowledge base.",
  "source": null
}
```

An empty or missing `question` is rejected with HTTP 422. If the vector database, local model, or another required service is unavailable, the API returns HTTP 503 with a user-safe error message.

## Tests and evaluation evidence

### Automated unit tests

Run the automated tests with:

```bash
pytest
```

The unit tests use test doubles for external services. They check PDF extraction, text normalization, website cleaning, chunk metadata, API validation, cross-source retrieval, unsupported questions, source attribution, and LLM prompts. They do not make paid API calls or require Ollama to be running.

### Ten-question evaluation

The evaluation covers handbook questions, ZAIO website questions, and questions that neither source can answer. Each result records the question, retrieved source, and generated answer. Run it with Ollama running and both sources indexed:

```bash
python -m scripts.run_evaluation
```

This sends handbook, ZAIO, and unsupported questions through retrieval and the local language model, prints the results, and saves them to `test-results.json`. This evaluation is separate from the automated unit tests.

## Assignment requirements covered

| Requirement | Project implementation |
|---|---|
| Load and extract the PDF | `src/ingestion.py` uses `pypdf` and retains page numbers |
| Crawl and clean the ZAIO website | `src/website_ingestion.py` removes boilerplate and traverses internal ZAIO pages |
| Split both sources into chunks | Page-aware and URL-aware chunking with configurable size and overlap |
| Generate and store embeddings | Sentence Transformers and one persistent Chroma collection |
| Retrieve across both sources | Chroma query through `src/vector_store.py` |
| Generate grounded answers | Local Ollama model receives only relevant retrieved context |
| Say when information is unavailable | Retrieval and answer-generation fallback/instructions |
| `POST /ask` with JSON and source | FastAPI endpoint returns `answer` and `source` |
| Handle invalid requests | Pydantic validation and safe service errors |
| Unit tests and evaluation evidence | `tests/` and `test-results.json` |
| Prepare for n8n | Import `workflows/handbook-ask.json` and set the API URL |

## Notes and limitations

- Answers depend on the quality of PDF text extraction and the passages retrieved. Check the cited handbook pages when using an answer.
- The handbook gives different programme durations in separate sections. The assistant is instructed to report both statements rather than silently choose one.
- This is a local demonstration application, not a production service. Do not expose it publicly without adding appropriate security and operational controls.
- Import `workflows/handbook-ask.json` into n8n. It accepts `{"question":"..."}` on its webhook, calls `POST /ask`, and returns `answer` and `source`.
