# Chat With PDF RAG engineering roadmap

[Setup and current behavior](README.md) · [Live application](https://ishank-document-search.vercel.app/) · [Health](https://ishank-document-search.vercel.app/api/health)

The hosted path sends extracted text to a request-scoped SQLite FTS5 index. PostgreSQL stores daily usage counts. The local CLI uses a persistent Chroma collection, Ollama embeddings and a configurable generator. Evaluate lexical retrieval and generated answers independently.

The following work is planned. Complete each phase’s acceptance checks before promoting the next release.

## Phase 1 · Immediate hardening and technical debt

- [x] Add endpoint tests for 150 and 151 pages, the 500,000-character boundary, empty text, punctuation-only queries and passages spanning overlapping chunks in `hosted/main.py`. Verify that a second request cannot read the first document.
- [x] Improve `hosted/web/app.mjs` messages for unreadable documents, PDFs requiring OCR, input limits and unavailable services. Separate database counter failures from extraction errors.
- [x] Remove question prefixes from `core/rag_engine.py` logs and inspect `rag_agent_orchestrator.py` and `core/mlflow_tracker.py` for prompt, source path and document leakage. Make external provider selection explicit before any content leaves a private installation.

**Acceptance** A two-page fixture cites the correct page, unrelated text returns no passage, over-limit input fails predictably and no test phrase survives in application logs, tracking records or PostgreSQL.

## Phase 2 · Production infrastructure and CI/CD

- [x] Convert `Dockerfile` to a multi-stage build with separate CLI and HTTP targets. Prepare PDF.js via `npm ci --omit=optional` in `demo/` and `python hosted/prepare.py` from the root. Copy only runtime assets to the HTTP image.
- [x] Extend `docker-compose.yml` with an API and a disposable PostgreSQL instance. Keep the CLI, Chroma volume and model runtime in an optional profile that the public search service cannot access.
- [ ] Extend the GitHub Actions workflow in `.github/workflows/ci.yml` beyond compilation and Docker builds. Add Ruff, `python -m unittest test_documents`, `npm test` in `demo/`, FTS5 availability checks and an actual PDF upload in a Vercel preview.

**Acceptance** Build from an empty cache and search a PDF with the model runtime disabled. The preview must load its own worker asset. Roll back the API and matching PDF.js worker together.

**Phase 2 verification**

Actions built the CLI and HTTP targets, tested FTS5 and ran the browser against Compose. A separate Chrome check uploaded and searched a PDF on the protected preview and production. Keep the PDF.js worker and API in the same release. The Actions preview job still needs the browser upload test.

The release used the Vercel CLI. The optional Actions deployment job still needs repository settings and a production token.

## Phase 3 · Observability and benchmarking

- [ ] Log structured JSON with request ID, page and chunk counts, index time, retrieval latency, result count and failure category. Use buckets for document size. Exclude filenames and raw text.
- [ ] Track model ID, embedding and generation times, retries, input and output tokens in MLflow for opted-in generation runs. Mark absent usage data as unavailable. Keep token metrics off the lexical path.
- [ ] Create a reviewed corpus of questions, expected passages and unanswerable cases. Automate recall at six, citation accuracy, unsupported-answer rate and warm p95 latency by retrieval mode.

**Acceptance** Publish a reproducible baseline and block any release that breaks page attribution or leaks document text. Require review of retrieval regressions or increased model usage before promotion.

## Phase 4 · Advanced feature expansion

- [ ] Combine lexical and vector candidates by reciprocal rank fusion in the private installation. Deduplicate overlapping passages and retain page offsets through chunking.
- [ ] Add a source panel and an abstention threshold tuned on held-out examples. Offer optional feedback on citation relevance without storing questions or passages by default.

**Acceptance** Compare with FTS5 alone on the same held-out corpus. Ship hybrid mode only when recall improves without worse citation accuracy, and preserve search-only behavior on provider timeout.
