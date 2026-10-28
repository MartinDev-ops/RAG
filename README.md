# Bootcamp Handbook RAG Assistant

A Python question-answering API that retrieves relevant passages from the March 2026 Fullstack AI Engineer Bootcamp handbook and asks an LLM to answer from those passages. The response includes source PDF page numbers.

## Project layout

```text
data/           Put the handbook PDF here
src/            PDF ingestion, vector search, answer generation, and API
tests/          Unit and API tests
workflows/      Importable n8n workflow
chroma_db/      Persistent vector index (created by ingestion)
```

## Prerequisites

- Python 3.9 or newer
- Ollama with the configured local chat model (default: `qwen2.5:3b`)
- n8n, only if using the workflow integration

## Setup

From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Put the handbook PDF at `data/handbook.pdf` (or configure `HANDBOOK_PATH` in `.env`). The default LLM setup uses Ollama locally and does not require an API key. Install Ollama, then download the model using `ollama pull qwen2.5:3b`. The embedding model is downloaded the first time indexing runs. Do not commit `.env`, API keys, or the private handbook.

## Index the handbook

Run this after adding or changing the PDF:

```bash
python -m src.ingestion
```

The persistent Chroma index is stored in `chroma_db/`. Re-running ingestion upserts deterministic chunk IDs instead of duplicating existing chunks. PDF page numbers in responses are one-based PDF positions.

## Start the API

```bash
uvicorn src.api:app --reload
```

Health check: `GET http://127.0.0.1:8000/health`

Ask a question:

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"How is my final grade calculated?"}'
```

Successful responses have this shape:

```json
{
  "answer": "Answer based on the handbook...",
  "source": "Page 12"
}
```

If multiple pages support an answer, `source` is formatted as e.g. `"Pages 12, 14"`. If the handbook does not provide relevant information, the answer says so and `source` is `"Not found in the handbook"`. An empty or missing question is rejected with HTTP 422. If required services are unavailable, the API responds with HTTP 503 and does not expose provider details.

## n8n readiness

The assignment requires the API to be ready for n8n integration; the n8n workflow itself is for the next practical. The API accepts JSON at `POST /ask` and returns JSON with `answer` and `source` fields.

## Optional n8n workflow example

Import `workflows/handbook-ask.json` in n8n. The workflow exposes a POST webhook at `/webhook/handbook-ask`, checks for a non-empty `question`, forwards it to the Python API, and responds with JSON.

The included URL `http://host.docker.internal:8000/ask` works for common local Docker Desktop setups on macOS and Windows. If n8n is installed differently, edit the **Ask Python API** node URL to the API address reachable from the n8n process. Start the API before activating/testing the workflow. Example request:

```bash
curl -X POST http://localhost:5678/webhook/handbook-ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"When are tutor support hours?"}'
```

Use the n8n test URL while executing a workflow manually; use the production URL after activating it. Do not expose the API or webhook publicly without appropriate access controls.

## Tests

```bash
pytest
```

Unit tests use stubs and do not require a live vector database, a model download, or paid LLM requests.

To run ten real handbook questions and print each question, source page(s), and generated answer, first start Ollama and make sure the configured model is available:

```bash
ollama pull qwen2.5:3b
python -m scripts.run_evaluation
```

The evaluation runner saves its question/source/answer results to `test-results.json` in the project root.

The `pytest` tests are automated unit tests: they check individual code behaviors using test doubles and do not call Ollama. The ten-question evaluation is a separate live retrieval-and-generation check. Submit `test-results.json` as evidence that lists each question, source page(s), and answer; the brief asks for those results, not screenshots specifically.

## Notes

- The handbook is the sole source of factual answers. When retrieved passages do not contain the answer, the assistant should say so rather than guess.
- The handbook reportedly gives differing programme durations in separate sections. The answer prompt directs the LLM to call out conflicting evidence.
- The current implementation uses Sentence Transformers embeddings, persistent Chroma storage, FastAPI, and an OpenAI-compatible chat-completions API. Ollama runs the configured model locally. ChatGPT Plus and OpenAI API billing are separate and are not needed for this setup.
