from abc import ABC, abstractmethod

from pydantic import BaseModel


class VectorMatch(BaseModel):
    id: str
    score: float
    metadata: dict[str, str | int | float | bool | None]


class VectorStore(ABC):
    @abstractmethod
    async def query(
        self,
        *,
        namespace: str,
        vector: list[float],
        top_k: int,
        filters: dict[str, str] | None = None,
    ) -> list[VectorMatch]:
        raise NotImplementedError
