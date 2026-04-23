import httpx
from celery import Task

from app.celery_app import celery_app
from app.services.vector_store import vector_store
from app.services.embedding import embedding_service
from app.services.llm import llm_service
from app.config import settings


@celery_app.task(bind=True)
def ingest_document_task(self: Task, url: str):
    try:
        import uuid
        
        document_id = str(uuid.uuid4())
        
        async def fetch_url():
            async with httpx.AsyncClient() as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.content
        
        import asyncio
        content = asyncio.run(fetch_url())
        
        from app.services.document_processor import document_processor
        text = document_processor.extract_text(content, url)
        chunks = document_processor.chunk_text(text)
        
        if not chunks:
            raise ValueError("No text content found in URL")
        
        embeddings = embedding_service.embed_texts(chunks)
        vector_store.upsert_vectors(document_id, chunks, embeddings)
        
        return {
            "document_id": document_id,
            "filename": url,
            "chunks_count": len(chunks),
            "status": "completed"
        }
    except Exception as e:
        self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(bind=True)
def query_async_task(self: Task, query: str, top_k: int = 5):
    try:
        query_vector = embedding_service.embed_single(query)
        results = vector_store.search(query_vector, top_k=top_k)
        
        if not results:
            raise ValueError("No documents found")
        
        context = "\n\n".join([r.payload.get("text", "") for r in results])
        
        import asyncio
        answer = asyncio.run(llm_service.generate(query, context))
        
        document_ids = list(set([r.payload.get("document_id", "") for r in results]))
        
        return {
            "answer": answer,
            "sources": [
                {"text": r.payload.get("text", "")[:200], "score": r.score}
                for r in results[:3]
            ],
            "document_ids": document_ids
        }
    except Exception as e:
        return {"error": str(e)}