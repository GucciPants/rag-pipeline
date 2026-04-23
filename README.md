# Production-Grade RAG Pipeline

A production-ready Retrieval Augmented Generation (RAG) pipeline built with FastAPI, Celery, Redis, Qdrant, and Prometheus. Designed for scalability and real-world deployment.

## Overview

This project demonstrates a production-grade RAG system that:

- **Ingests documents** from files (PDF, DOCX, DOC, HTML, TXT, MD)
- **Embeds text** using OpenRouter API with local fallback
- **Stores vectors** in Qdrant for similarity search
- **Generates answers** using LLM via OpenRouter
- **Caches responses** in Redis for performance
- **Monitors metrics** via Prometheus
- **Frontend UI** for easy document management

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  REST API   │────▶│   Celery     │────▶│  Workers   │
│  (FastAPI)  │     │  (queue)    │     │ (ingest)   │
└─────────────┘     └──────────────┘     └─────────────┘
       │                                         │
       ▼                                         ▼
┌─────────────┐                         ┌─────────────┐
│  Frontend   │                         │   Qdrant   │
│   (nginx)   │                         │ (vectors)  │
└─────────────┘                         └─────────────┘
       │                                         │
       ▼                                         ▼
┌─────────────┐                         ┌─────────────┐
│ Prometheus │                         │  Redis     │
│  (metrics)  │                         │ (cache)    │
└─────────────┘                         └─────────────┘
```

## Tech Stack

| Component | Technology |
|------------|------------|
| REST API | FastAPI |
| Frontend | Vanilla JS + nginx |
| Async Tasks | Celery + Redis |
| Vector Database | Qdrant |
| Caching | Redis |
| Embedding Model | OpenRouter (`text-embedding-3-small`) + local fallback (`all-MiniLM-L6-v2`) |
| LLM | OpenRouter (Google Gemini Flash) |
| Monitoring | Prometheus |
| Container | Docker Compose |
| Document Parsing | pypdf, python-docx, BeautifulSoup, antiword |

## Features

- **Multi-format document support**: PDF, DOCX, DOC, HTML, TXT, MD
- **Local embedding fallback**: Works without API key using sentence-transformers
- **Synchronous & Asynchronous queries**: Fast sync endpoint or background processing
- **Vector similarity search**: Cosine similarity in Qdrant
- **Response caching**: Redis-based caching to reduce LLM calls
- **Prometheus metrics**: Full observability
- **Health checks**: Redis and Qdrant availability
- **Production-ready**: Error handling, logging, rate limiting
- **User-friendly frontend**: Upload, query, and manage documents easily

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/upload` | Upload and ingest a file |
| POST | `/api/v1/ingest-url` | Ingest content from URL |
| POST | `/api/v1/query` | Query with RAG (synchronous) |
| GET | `/api/v1/documents` | List all indexed documents |
| DELETE | `/api/v1/documents/{id}` | Delete a document |
| GET | `/api/v1/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

## Quick Start

### Prerequisites

- Docker & Docker Compose
- OpenRouter API key (optional for local fallback)

### Setup

1. Clone the repository
2. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
3. Add your OpenRouter API key (optional - local fallback works without):
   ```env
   OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

4. Build and run:
   ```bash
   docker compose build
   docker compose up -d
   ```

5. Access the frontend:
   ```
   http://localhost:80
   ```

6. Or test with curl:
   ```bash
   curl http://localhost:8000/api/v1/health
   ```

### Usage via Frontend

1. Open http://localhost:80 in your browser
2. Upload a document using the drag & drop interface
3. Ask questions in the query box
4. View indexed documents and statistics

### Usage via API

1. Upload a document:
   ```bash
   curl -X POST -F "file=@document.pdf" http://localhost:8000/api/v1/upload
   ```

2. Query:
   ```bash
   curl -X POST -H "Content-Type: application/json" \
     -d '{"query": "What is this document about?", "top_k": 5}' \
     http://localhost:8000/api/v1/query
   ```

## Project Structure

```
rag-pipeline/
├── app/
│   ├── api/
│   │   └── routes.py          # REST API endpoints
│   ├── services/
│   │   ├── vector_store.py  # Qdrant integration
│   │   ├── embedding.py     # OpenRouter + local fallback
│   │   ├── llm.py            # OpenRouter LLM
│   │   ├── cache.py          # Redis caching
│   │   └── document_processor.py
│   ├── workers/
│   │   └── tasks.py         # Celery tasks
│   ├── config.py            # Configuration
│   ├── models.py            # Pydantic models
│   ├── metrics.py           # Prometheus metrics
│   └── main.py               # FastAPI app
├── frontend/
│   ├── index.html           # Frontend UI
│   ├── styles.css           # Styling
│   └── app.js               # Frontend logic
├── tests/
│   └── test_core.py
├── docker-compose.yml
├── Dockerfile.api
├── requirements.txt
├── prometheus.yml
└── .env.example
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `REDIS_URL` | Redis connection | `redis://redis:6379/0` |
| `QDRANT_URL` | Qdrant URL | `http://qdrant:6333` |
| `OPENROUTER_API_KEY` | OpenRouter API key | (optional) |
| `CELERY_BROKER_URL` | Celery broker | `redis://redis:6379/0` |

## Monitoring

Prometheus metrics available at `http://localhost:8000/metrics`:

- `documents_ingested_total` - Total documents ingested
- `queries_total` - Total queries
- `query_latency_seconds` - Query latency histogram

## Why This Portfolio Project?

This project demonstrates:

- **Full-stack development**: From API to database
- **Async processing**: Celery for background tasks
- **Production concerns**: Logging, monitoring, health checks
- **Containerization**: Full Docker setup
- **Scalability design**: Horizontally scalable architecture
- **Modern AI integration**: OpenRouter API + local fallback
- **Frontend development**: User-friendly web interface

## License

MIT

## Author

Built for AI Engineer portfolio demonstration.