# Chat With PDF RAG

**[Live Demo](https://ishank-document-search.vercel.app/) · [API health](https://ishank-document-search.vercel.app/api/health)**

PDF.js extracts text on the device. The client sends extracted text and the query to FastAPI, which uses SQLite FTS5 for ranked excerpts in an in-memory index that closes after each request. Ollama generation is available only in the local installation. To prepare PDF.js assets run `npm ci --omit=optional` inside `demo/`, then `python hosted/prepare.py` from the project root. The hosted service saves only daily usage counts in PostgreSQL. Use non-sensitive inputs. From `hosted/`, run `python -m pip install -r requirements.txt`, set a dedicated server-side `DATABASE_URL` with TLS and run `python -m uvicorn main:app`. Deploy this directory to Vercel as FastAPI with an isolated database per environment.

## Next-stage engineering plan

[Engineering roadmap](ROADMAP.md) · Planned work and release criteria

1. **Hardening.** Page citation, request isolation, limit and counter failure checks are in test_search.py. Run python -m unittest test_search with the hosted dependencies and httpx.
2. **Infrastructure and CI/CD.** Extend existing Docker, Compose and GitHub Actions checks to the hosted PDF.js and FastAPI release.
3. **Observability and benchmarks.** Track retrieval quality, generation latency and provider-reported token counts separately.
4. **Feature expansion.** Evaluate hybrid retrieval with verifiable citations and an explicit no-answer path.

## Offline edition and local stack

The previous Pages URL redirects to the hosted service. The local browser build below runs separately.

Search text PDFs, Markdown and TXT files with local PDF.js extraction and ranked keyword matches. The browser returns cited excerpts, including PDF page numbers. It never uploads documents and does not run a generative model. Limits are 10 MiB, 150 pages and 500,000 extracted characters. Scanned files require OCR first.

To build the browser demo with Node.js 24, enter `demo/`, run `npm ci --omit=optional`, `npm test`, then `npm run build`. Serve it with `python -m http.server 8080 --directory dist`. No browser environment variables are required.

The Python 3.11 CLI adds DOCX ingestion, vector search and model-generated answers. Install the dependencies below, pull `nomic-embed-text` and `llama3` in Ollama, then run `python cli.py`. Use only non-sensitive inputs. The CLI removes prompts and source paths from application logs. Review historical logs before sharing. Set ALLOW_EXTERNAL_CONTENT=true only after reviewing a remote provider. Choosing Gemini sends prompts and retrieved context to that service. Run `python -m unittest test_documents` to check the document readers.


Retrieval-Augmented Generation project for loading documents, creating embeddings, storing chunks in ChromaDB, and answering questions through a configurable LLM provider.

## Features

- CLI workflow for document ingestion, document Q&A, summarization, resume ATS analysis, database stats, and database reset.
- ChromaDB persistent vector store.
- Ollama embeddings with `nomic-embed-text`.
- Switchable LLM provider through environment variables.
- Gemini 2.5 Flash support through `langchain-google-genai`.
- MLflow tracking for ingestion, query, summary, and resume analysis runs.
- Docker and Docker Compose setup.
- GitHub Actions checks for Python compilation and Docker image builds.

## Project Structure

```text
.
├── app.py
├── cli.py
├── rag_agent_orchestrator.py
├── core/
│   ├── config.py
│   ├── document_loader.py
│   ├── embedding_manager.py
│   ├── logger_config.py
│   ├── mlflow_tracker.py
│   ├── rag_engine.py
│   ├── semantic_chunker.py
│   └── vector_db_manager.py
├── news_articles/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Setup

Create and activate a virtual environment.

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies.

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` for local overrides and keep that file private. The Gemini provider needs a Google API key.

```env
ALLOW_EXTERNAL_CONTENT=true
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.5-flash
GOOGLE_API_KEY=your_api_key_here
```

The app still uses Ollama for embeddings by default, so keep Ollama running with the embedding model available.

```bash
ollama pull nomic-embed-text
```

For local Ollama generation instead of Gemini:

```env
LLM_PROVIDER=ollama
LLM_MODEL=llama3
OLLAMA_BASE_URL=http://localhost:11434
```

## Run

Start the CLI.

```bash
python app.py
```

Run the programmatic example.

```bash
python app.py --programmatic
```

## Docker

Build and run with Docker Compose.

```bash
docker compose up --build
```

The compose file mounts these local folders into the container:

- `news_articles`
- `chroma_persistent_storage`
- `logs`
- `mlruns`

When using Ollama from Docker on Windows or macOS, set:

```env
OLLAMA_BASE_URL=http://host.docker.internal:11434
```

## MLflow

MLflow is enabled by default.

```env
ENABLE_MLFLOW=true
MLFLOW_TRACKING_URI=file:./mlruns
MLFLOW_EXPERIMENT_NAME=chat-with-pdf-rag
```

Open the local MLflow UI after running the app.

```bash
mlflow ui --backend-store-uri ./mlruns
```

## GitHub Actions

The CI workflow checks the local stack on pushes to `main` and on pull requests.

- Dependency installation.
- Python compile checks.
- Docker image build.

## Environment Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama` | `gemini` or `ollama`. |
| `LLM_MODEL` | `llama3` | Chat model name. Use `gemini-2.5-flash` for Gemini. |
| `GOOGLE_API_KEY` | empty | Required when `LLM_PROVIDER=gemini`. |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API URL. |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Ollama embedding model. |
| `CHROMA_PATH` | `chroma_persistent_storage` | Chroma persistence directory. |
| `CHROMA_COLLECTION` | `rag_documents` | Chroma collection name. |
| `LOG_LEVEL` | `INFO` | Application log level. |
| `LOG_FILE` | `rag_agent.log` | Log filename under `logs/`. |
| `ENABLE_MLFLOW` | `true` | Enables MLflow tracking. |
| `MLFLOW_TRACKING_URI` | `file:./mlruns` | MLflow tracking store. |
| `MLFLOW_EXPERIMENT_NAME` | `chat-with-pdf-rag` | MLflow experiment name. |

## Container and delivery

Set `DB_PASSWORD` to a disposable random hex string. The API uses a temporary PostgreSQL instance on an isolated network. Run `npm ci --prefix demo --omit=optional` and `python hosted/prepare.py` before packaging. Use `docker compose run --rm browser` for the PDF upload test. Run `python package_api.py ../release` to prepare an empty Vercel directory. For private use, run `docker compose --profile private up --build cli`. The separate internal model network cannot reach the internet. Provision approved offline model weights first. Do not enable remote ingestion without a dedicated outbound allowlist. Never share private model or Chroma volumes with the public API.

Run `docker compose up --build --wait api` then `python check_release.py http://127.0.0.1:8000`. Set `APP_PORT` to change the loopback port. The API runs as UID 10001 with a read-only filesystem. `docker compose down` keeps named volumes.

The Verified delivery workflow runs checks on pull requests and the default branch. Only the allowlisted release is archived. To enable the gated deployment job, configure repository variables `VERCEL_PROJECT_ID` and `VERCEL_ORG_ID` and the production environment secret `VERCEL_TOKEN`. Leave them unset for CLI releases. Never put provider credentials in the image or build artifact.

Use the workflow's downloaded release directory for CLI deployment. Run `vercel deploy` there, verify the preview and deploy the same files with `vercel deploy --prod` to use production settings. For rollback, select the previous verified production deployment in Vercel and restore the entire release. Do not mix assets across versions.
