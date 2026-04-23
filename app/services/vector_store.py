from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import uuid

from app.config import settings


class VectorStoreService:
    def __init__(self):
        self.client = QdrantClient(url=settings.qdrant_url)
        self.collection_name = settings.qdrant_collection_name
    
    def create_collection(self):
        collections = self.client.get_collections().collections
        if self.collection_name not in [c.name for c in collections]:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=settings.embedding_dimension,
                    distance=Distance.COSINE
                )
            )
    
    def upsert_vectors(self, document_id: str, chunks: list[str], vectors: list[list[float]], filename: str = None):
        points = [
            PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload={
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": i,
                    "text": chunk
                }
            )
            for i, (chunk, vector) in enumerate(zip(chunks, vectors))
        ]
        
        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )
    
    def search(self, query_vector: list[float], top_k: int = 5, filter_document_id: str | None = None):
        query_kwargs = {
            "collection_name": self.collection_name,
            "query_vector": query_vector,
            "limit": top_k,
        }
        if filter_document_id:
            query_kwargs["query_filter"] = {
                "must": [
                    {"key": "document_id", "match": {"value": filter_document_id}}
                ]
            }
        
        results = self.client.search(**query_kwargs)
        return results
    
    def delete_by_document_id(self, document_id: str):
        self.client.delete(
            collection_name=self.collection_name,
            points_selector={
                "filter": {
                    "must": [
                        {"key": "document_id", "match": {"value": document_id}}
                    ]
                }
            }
        )
    
    def get_all_documents(self) -> list[tuple[str, str]]:
        results = self.client.scroll(
            collection_name=self.collection_name,
            limit=10000,
            with_vectors=False
        )
        documents = {}
        for point in results[0]:
            if point.payload:
                doc_id = point.payload.get("document_id")
                filename = point.payload.get("filename", doc_id)
                if doc_id:
                    documents[doc_id] = filename
        return list(documents.items())
    
    def get_document_chunks_count(self, document_id: str) -> int:
        results = self.client.scroll(
            collection_name=self.collection_name,
            limit=10000,
            with_vectors=False
        )
        count = 0
        for point in results[0]:
            if point.payload and point.payload.get("document_id") == document_id:
                count += 1
        return count


vector_store = VectorStoreService()