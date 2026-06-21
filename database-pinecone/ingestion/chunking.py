from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    chunk_id: str
    text: str
    page_start: int | None = None
    page_end: int | None = None


def chunk_text(*, document_id: str, text: str) -> list[TextChunk]:
    if not text.strip():
        return []
    return [TextChunk(chunk_id=f"{document_id}-chunk-1", text=text)]
