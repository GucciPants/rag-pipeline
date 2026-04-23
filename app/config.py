from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"
    google_application_credentials: str = "credentials.json"
    openrouter_api_key: str = ""
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    
    qdrant_collection_name: str = "rag_documents"
    embedding_model: str = "openai/text-embedding-3-small"
    embedding_dimension: int = 1536
    
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    openrouter_model: str = "google/gemini-flash-1.5-flash"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    
    class Config:
        env_file = ".env"


settings = Settings()