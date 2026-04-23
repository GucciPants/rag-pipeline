import json
import hashlib
from typing import Optional

import redis.asyncio as redis

from app.config import settings


class CacheService:
    def __init__(self):
        self.redis_url = settings.redis_url
        self._client: Optional[redis.Redis] = None
    
    async def get_client(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
        return self._client
    
    def _hash_key(self, text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()
    
    async def get(self, key: str) -> Optional[str]:
        client = await self.get_client()
        value = await client.get(self._hash_key(key))
        return value
    
    async def set(self, key: str, value: str, ttl: int = 3600):
        client = await self.get_client()
        await client.set(
            self._hash_key(key),
            value,
            ex=ttl
        )
    
    async def delete(self, key: str):
        client = await self.get_client()
        await client.delete(self._hash_key(key))
    
    async def close(self):
        if self._client:
            await self._client.close()


cache_service = CacheService()