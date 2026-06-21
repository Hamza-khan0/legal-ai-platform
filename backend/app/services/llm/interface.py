from abc import ABC, abstractmethod
from collections.abc import Sequence

from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: str
    content: str


class LLMProvider(ABC):
    @abstractmethod
    async def generate_text(self, messages: Sequence[ChatMessage]) -> str:
        raise NotImplementedError
