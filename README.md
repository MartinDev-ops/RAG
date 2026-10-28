# Bootcamp Handbook Question-Answering Assistant

## Project overview.

This project is a Python Retrieval-Augmented Generation (RAG) assistant for the March 2026 Fullstack AI Engineer Bootcamp handbook. A student sends a question to the `POST /ask` API. The application searches handbook passages in a vector database, gives the relevant passages to a language model, and returns an answer with the PDF page references. If the handbook does not contain enough information, the assistant is instructed to say so instead of guessing.

The project is built for the assignment requirements: handbook processing, semantic retrieval, grounded answer generation, a JSON API, automated unit tests, and a ten-question evaluation. The API is prepared for future n8n integration; the brief says the n8n workflow will be covered in the next practical.

## How the RAG application works

1. **Load and extract:** `pypdf` extracts text page by page from the handbook PDF. The extraction step normalizes the handbook's spaced-letter text and retains one-based PDF page numbers.
2. **Chunk:** Text is split into manageable chunks while keeping page metadata. Chunk IDs are deterministic so rerunning ingestion updates existing records rather than adding duplicates.
3. **Embed and store:** Chroma uses the configured Sentence Transformers model to embed the handbook chunks and store them persistently.
4. **Retrieve:** For each question, Chroma embeds the query using the same embedding function and returns the most relevant chunks.
5. **Generate:** The local Ollama language model receives the question and retrieved text, and is instructed to answer only from the handbook, identify insufficient information, and acknowledge conflicting statements.
6. **Return:** FastAPI returns a JSON answer and the PDF pages associated with the retrieved passages.

## Project structure

```text
data/                     Place the course handbook PDF here
src/
  api.py                  FastAPI endpoints and request validation
  answering.py            Grounded LLM answer generation
  config.py               Environment-based configuration
  ingestion.py            PDF extraction, chunking, and indexing command
  service.py              Retrieval and answer service
  vector_store.py         Persistent Chroma database
tests/                    Automated unit and API tests
scripts/run_evaluation.py Ten-question handbook evaluation
test-results.json         Question, source-page, and answer evidence
requirements.txt          Python dependencies
workflows/                Optional example for a later n8n practical
```

The handbook PDF and generated Chroma database are kept out of Git. Add the PDF locally as `data/handbook.pdf` before running ingestion. Do not commit credentials, private configuration, or course material unless you have permission to share it.

## Requirements

- Python 3.9 or newer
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

## Process and index the handbook

Run this once during setup, and again if the handbook changes:

```bash
python -m src.ingestion
```

The index is saved in `chroma_db/`. Repeating ingestion uses deterministic chunk IDs to avoid duplicate records. The `page` source values refer to one-based PDF page positions.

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
  "source": "Pages 9, 14"
}
```

`source` lists the PDF pages returned by retrieval. The answer may identify the page that directly supports the fact. If no passages are found, the API returns an answer indicating that the handbook has no relevant information and sets `source` to `"Not found in the handbook"`.

An empty or missing `question` is rejected with HTTP 422. If the vector database, local model, or another required service is unavailable, the API returns HTTP 503 with a user-safe error message.

## Tests and evaluation evidence

### Automated unit tests

Run the automated tests with:

```bash
pytest
```

The unit tests use test doubles for external services. They check PDF extraction and text normalization, chunk boundaries and metadata, API success and validation errors, retrieval/answer service behavior, source pages, and the LLM prompt. They do not make paid API calls or require Ollama to be running.

### Ten real handbook questions

The assignment rubric separately asks for at least ten meaningful handbook questions, with each question, source page(s), and answer. Run the evaluation with Ollama running and the handbook already indexed:

```bash
python -m scripts.run_evaluation
```

This sends ten varied questions through retrieval and the local language model, prints the results, and saves them to `test-results.json`. This evaluation is separate from the automated unit tests. The JSON report is the written test evidence; screenshots are not required by the brief unless the instructor asks for them.

## Assignment requirements covered

| Requirement | Project implementation |
|---|---|
| Load and extract the PDF | `src/ingestion.py` uses `pypdf` and retains page numbers |
| Split text into chunks | Page-aware chunking with configurable size and overlap |
| Generate and store embeddings | Sentence Transformers embedding function and persistent Chroma |
| Embed questions and retrieve relevant chunks | Chroma query through `src/vector_store.py` |
| Generate answers from handbook context | Local Ollama model with handbook-only instructions |
| Say when information is unavailable | Retrieval and answer-generation fallback/instructions |
| `POST /ask` with JSON and source | FastAPI endpoint returns `answer` and `source` |
| Handle invalid requests | Pydantic validation and safe service errors |
| Unit tests and ten-question evidence | `tests/` and `test-results.json` |
| Prepare for n8n | JSON API is ready to call; workflow configuration is for the next practical |

## Notes and limitations

- Answers depend on the quality of PDF text extraction and the passages retrieved. Check the cited handbook pages when using an answer.
- The handbook gives different programme durations in separate sections. The assistant is instructed to report both statements rather than silently choose one.
- This is a local demonstration application, not a production service. Do not expose it publicly without adding appropriate security and operational controls.
- `workflows/handbook-ask.json` is an optional example only; importing or configuring an n8n workflow is not part of this practical's stated deliverables.
