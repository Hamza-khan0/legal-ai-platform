from abc import ABC, abstractmethod


class TemporaryMemoryStore(ABC):
    @abstractmethod
    async def set_json(self, *, key: str, value: dict[str, object], ttl_seconds: int) -> None:
        raise NotImplementedError

    @abstractmethod
    async def get_json(self, *, key: str) -> dict[str, object] | None:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, *, key: str) -> None:
        raise NotImplementedError
