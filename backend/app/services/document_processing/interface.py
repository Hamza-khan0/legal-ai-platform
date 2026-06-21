from abc import ABC, abstractmethod

from pydantic import BaseModel, Field


class ExtractedDocumentText(BaseModel):
    text: str
    page_count: int | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class DocumentProcessor(ABC):
    @abstractmethod
    async def extract_text(self, *, object_key: str, content_type: str) -> ExtractedDocumentText:
        raise NotImplementedError
