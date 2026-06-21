from app.core.config import Settings
from app.services.vector_store.interface import VectorMatch, VectorStore


class PineconeVectorStore(VectorStore):
    def __init__(self, settings: Settings) -> None:
        if not settings.pinecone_api_key or not settings.pinecone_index_name:
            raise ValueError("Pinecone API key and index name are required")
        self._api_key = settings.pinecone_api_key
        self._index_name = settings.pinecone_index_name

    async def query(
        self,
        *,
        namespace: str,
        vector: list[float],
        top_k: int,
        filters: dict[str, str] | None = None,
    ) -> list[VectorMatch]:
        raise RuntimeError("Vector retrieval is not enabled during Phase 1 initialization")
