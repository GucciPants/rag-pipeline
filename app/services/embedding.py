import httpx
from app.config import settings


class EmbeddingService:
    def __init__(self):
        self.api_key = settings.openrouter_api_key
        self.base_url = settings.openrouter_base_url
        self.model = "openai/text-embedding-3-small"
        self.dimension = 1536
        
        if not self.api_key:
            print("WARNING: OPENROUTER_API_KEY not set, using sentence-transformers fallback")
            self._init_local()
        else:
            try:
                from sentence_transformers import SentenceTransformer
                self.local_model = None
                self.initialized = True
                print("Using OpenRouter embeddings")
            except ImportError:
                self._init_local()
    
    def _init_local(self):
        try:
            from sentence_transformers import SentenceTransformer
            self.local_model = SentenceTransformer("all-MiniLM-L6-v2")
            self.model = "sentence-transformers"
            self.dimension = 384
            self.initialized = True
            print("Embedding model loaded: all-MiniLM-L6-v2 (fallback)")
        except Exception as e:
            print(f"Failed to initialize embedding model: {e}")
            self.initialized = False
    
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not self.initialized:
            raise RuntimeError("Embedding model not initialized")
        
        if self.local_model:
            embeddings = self.local_model.encode(texts)
            return embeddings.tolist()
        
        return self._openrouter_embed(texts)
    
    def embed_single(self, text: str) -> list[float]:
        if not self.initialized:
            raise RuntimeError("Embedding model not initialized")
        
        if self.local_model:
            embedding = self.local_model.encode([text])
            return embedding[0].tolist()
        
        result = self._openrouter_embed([text])
        return result[0]
    
    def _openrouter_embed(self, texts: list[str]) -> list[list[float]]:
        if not self.api_key:
            raise RuntimeError("OPENROUTER_API_KEY required for OpenRouter embeddings")
        
        async def call():
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/embeddings",
                    json={
                        "model": self.model,
                        "input": texts
                    },
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    }
                )
                if response.status_code != 200:
                    print(f"Embedding error {response.status_code}: {response.text[:200]}")
                response.raise_for_status()
                data = response.json()
                if "error" in data:
                    print(f"Embedding API error: {data}")
                    raise RuntimeError(f"Embedding API error: {data.get('error', {}).get('message', 'Unknown error')}")
                if "data" not in data:
                    print(f"Embedding missing data: {data}")
                return [item["embedding"] for item in data["data"]]
        
        return self._sync_wrapper(call)
    
    def _sync_wrapper(self, coro):
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, coro())
                    return future.result()
            else:
                return asyncio.run(coro())
        except RuntimeError:
            return asyncio.run(coro())


embedding_service = EmbeddingService()