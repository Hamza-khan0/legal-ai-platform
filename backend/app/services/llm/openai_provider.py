from collections.abc import Sequence
from typing import Any

from openai import AsyncOpenAI

from app.core.config import Settings
from app.services.llm.interface import ChatMessage, LLMProvider


class OpenAIProvider(LLMProvider):
    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured")
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        self._default_model = settings.openai_default_model

    async def generate_text(self, messages: Sequence[ChatMessage]) -> str:
        input_payload: Any = [message.model_dump() for message in messages]
        response = await self._client.responses.create(
            model=self._default_model,
            input=input_payload,
        )
        return response.output_text
