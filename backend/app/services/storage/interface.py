from abc import ABC, abstractmethod
from typing import BinaryIO


class ObjectStorage(ABC):
    @abstractmethod
    async def put_object(
        self,
        *,
        bucket: str,
        key: str,
        body: BinaryIO,
        content_type: str,
    ) -> str:
        raise NotImplementedError

    @abstractmethod
    async def delete_object(self, *, bucket: str, key: str) -> None:
        raise NotImplementedError
