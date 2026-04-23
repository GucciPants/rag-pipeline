import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from celery import group

from app.models import (
    UploadResponse,
    QueryRequest,
    QueryResponse,
    TaskStatusResponse,
    HealthResponse,
    Document,
)
from app.services.vector_store import vector_store
from app.services.embedding import embedding_service
from app.services.document_processor import document_processor
from app.services.llm import llm_service
from app.services.cache import cache_service
from app.celery_app import celery_app
from app.workers.tasks import (
    ingest_document_task,
    query_async_task,
)
from app.metrics import (
    documents_ingested_total,
    queries_total,
    query_latency,
)


router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    content = await file.read()
    
    text = document_processor.extract_text(content, file.filename)
    chunks = document_processor.chunk_text(text)
    
    if not chunks:
        raise HTTPException(status_code=400, detail="No text content found in document")
    
    document_id = str(uuid.uuid4())
    
    embeddings = embedding_service.embed_texts(chunks)
    
    vector_store.upsert_vectors(document_id, chunks, embeddings, file.filename)
    
    documents_ingested_total.inc()
    
    return UploadResponse(
        document_id=document_id,
        filename=file.filename,
        chunks_count=len(chunks),
        status="completed"
    )


@router.post("/ingest-url", response_model=UploadResponse)
async def ingest_url(url: str):
    import httpx
    
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        response.raise_for_status()
    
    text = document_processor.extract_text(response.content, url)
    chunks = document_processor.chunk_text(text)
    
    if not chunks:
        raise HTTPException(status_code=400, detail="No text content found in URL")
    
    document_id = str(uuid.uuid4())
    
    embeddings = embedding_service.embed_texts(chunks)
    
    vector_store.upsert_vectors(document_id, chunks, embeddings, file.filename)
    
    documents_ingested_total.inc()
    
    return UploadResponse(
        document_id=document_id,
        filename=url,
        chunks_count=len(chunks),
        status="completed"
    )


@router.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    start_time = datetime.now()
    
    cached = await cache_service.get(request.query)
    if cached:
        queries_total.inc()
        import json
        data = json.loads(cached)
        return QueryResponse(**data)
    
    query_vector = embedding_service.embed_single(request.query)
    
    results = vector_store.search(query_vector, top_k=request.top_k)
    
    if not results:
        raise HTTPException(status_code=404, detail="No documents found")
    
    context = "\n\n".join([r.payload.get("text", "") for r in results])
    
    answer = await llm_service.generate(request.query, context)
    
    document_ids = list(set([r.payload.get("document_id", "") for r in results]))
    
    response_data = {
        "answer": answer,
        "sources": [
            {"text": r.payload.get("text", "")[:200], "score": r.score}
            for r in results[:3]
        ],
        "document_ids": document_ids
    }
    
    import json
    await cache_service.set(request.query, json.dumps(response_data))
    
    queries_total.inc()
    
    duration = (datetime.now() - start_time).total_seconds()
    query_latency.observe(duration)
    
    return QueryResponse(**response_data)


@router.post("/query/async")
async def query_async(request: QueryRequest):
    task = query_async_task.delay(request.query, request.top_k)
    return {"task_id": task.id, "status": "pending"}


@router.get("/query/async/{task_id}", response_model=TaskStatusResponse)
async def get_query_status(task_id: str):
    task = celery_app.AsyncResult(task_id)
    
    if task.ready():
        if task.successful():
            return TaskStatusResponse(
                task_id=task_id,
                status="completed",
                result=task.result
            )
        else:
            return TaskStatusResponse(
                task_id=task_id,
                status="failed",
                error=str(task.info)
            )
    else:
        return TaskStatusResponse(
            task_id=task_id,
            status="pending"
        )


@router.get("/documents", response_model=list[Document])
async def list_documents():
    docs = vector_store.get_all_documents()
    return [
        Document(
            id=doc_id,
            filename=filename,
            source="unknown",
            created_at=datetime.now(),
            chunks_count=vector_store.get_document_chunks_count(doc_id)
        )
        for doc_id, filename in docs
    ]


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    vector_store.delete_by_document_id(document_id)
    return {"status": "deleted", "document_id": document_id}


@router.get("/health", response_model=HealthResponse)
async def health_check():
    redis_status = "healthy"
    qdrant_status = "healthy"
    
    try:
        client = vector_store.client
        client.get_collections()
    except Exception:
        qdrant_status = "unhealthy"
    
    return HealthResponse(
        status="healthy" if redis_status == "healthy" and qdrant_status == "healthy" else "degraded",
        redis=redis_status,
        qdrant=qdrant_status
    )