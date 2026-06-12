---
title: Chat with PDF RAG
emoji: 📄
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
license: mit
---

# Chat with PDF RAG

Upload PDFs, ask questions, and get **grounded answers with page citations** — powered by RAG (Retrieval-Augmented Generation).

- **Per-conversation PDFs** — each chat has its own documents
- **Streaming answers** via Groq (`llama-3.3-70b-versatile`)
- **Source citations** with file name, page number, and snippet
- **Conversation memory** for multi-turn follow-ups
- **Modern vanilla JS UI** with modals and snack notifications

## Tech stack

| Layer | Technology |
|---|---|
| API | FastAPI |
| LLM | Groq — `llama-3.3-70b-versatile` |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector DB | ChromaDB (local persistence) |
| PDF parsing | PyPDF |
| UI | Vanilla HTML / CSS / JS |

## Deploy on Hugging Face Spaces

This repo is ready for **Docker** Spaces deployment.

### 1. Create the Space

1. Go to [huggingface.co/new-space](https://huggingface.co/new-space)
2. Choose **Docker** as the SDK
3. Connect this GitHub repo: `ShabiGardezi/chat-with-pdf`

### 2. Add secrets

In your Space → **Settings** → **Repository secrets**, add:

| Secret | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | **Yes** | Free API key from [console.groq.com](https://console.groq.com) |

### 3. Build & run

HF Spaces builds from the `Dockerfile` and exposes the app on port **7860**.

> **Note:** Free Spaces have **ephemeral storage** — uploaded PDFs and the vector DB are lost on restart. For persistent data, use a paid Space with persistent storage or deploy via Docker Compose on your own server.

## Run locally

```bash
# Clone
git clone https://github.com/ShabiGardezi/chat-with-pdf.git
cd chat-with-pdf

# Environment
cp .env.example .env
# Edit .env and set GROQ_API_KEY

# Option A — Python venv
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000

# Option B — Docker Compose
docker compose up --build
```

Open **http://localhost:8000** (or your Space URL on Hugging Face).

## API endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Web UI |
| `GET` | `/health` | Health check |
| `POST` | `/upload` | Upload & index PDF(s) for a conversation |
| `POST` | `/chat` | Ask a question (JSON response) |
| `POST` | `/chat/stream` | Ask a question (SSE stream) |
| `GET` | `/docs` | Swagger UI |

## Project structure

```
app/
  main.py              # FastAPI app factory
  config.py            # Settings (env-driven)
  core/logging_config.py
  routes/              # HTTP layer (upload, chat)
  schemas/             # Pydantic request/response models
  services/            # Business logic (RAG pipeline)
frontend/              # Vanilla JS single-page UI
tests/                 # pytest suite
Dockerfile             # Production + HF Spaces image
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## License

MIT
