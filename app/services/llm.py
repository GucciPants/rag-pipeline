import httpx
from typing import Optional

from app.config import settings


class LLMService:
    def __init__(self):
        self.api_key = settings.openrouter_api_key
        self.base_url = settings.openrouter_base_url
        self.model = settings.openrouter_model
    
    async def generate(
        self,
        prompt: str,
        context: str,
        system_prompt: Optional[str] = None
    ) -> str:
        if not self.api_key:
            return "OpenRouter API key not configured. Please set OPENROUTER_API_KEY environment variable."
        
        if system_prompt is None:
            system_prompt = "You are a helpful assistant. Answer the user's question based on the provided context. If the answer cannot be found in the context, say so."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"Context:\n---\n{context}\n---\n\nQuestion: {prompt}\n\nAnswer:"
            }
        ]
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": self.model,
                    "messages": messages
                },
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]


llm_service = LLMService()