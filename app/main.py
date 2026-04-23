from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.config import settings
from app.api import routes
from app.services.vector_store import vector_store


def create_app() -> FastAPI:
    app = FastAPI(
        title="RAG Pipeline API",
        description="Production-grade RAG pipeline with FastAPI, Celery, Qdrant",
        version="1.0.0",
    )

    @app.on_event("startup")
    async def startup_event():
        vector_store.create_collection()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    app.include_router(routes.router, prefix="/api/v1")

    return app


app = create_app()