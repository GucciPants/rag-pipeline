from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class DocumentBase(BaseModel):
    id: str
    filename: str
    source: str
    created_at: datetime


class Document(DocumentBase):
    chunks_count: int


class DocumentInDB(DocumentBase):
    chunks_count: int
    vector_ids: list[str]


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    chunks_count: int
    status: str


class QueryRequest(BaseModel):
    query: str
    top_k: int = 5


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]
    document_ids: list[str]


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    result: Optional[dict] = None
    error: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    redis: str
    qdrant: str