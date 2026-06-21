from abc import ABC, abstractmethod

import httpx

from app.core.config import Settings
from app.services.jurisdiction.schemas import JurisdictionQuery, JurisdictionSource


class JurisdictionKnowledgeBaseClient(ABC):
    @abstractmethod
    async def search(self, query: JurisdictionQuery) -> list[JurisdictionSource]:
        raise NotImplementedError


class HttpJurisdictionKnowledgeBaseClient(JurisdictionKnowledgeBaseClient):
    def __init__(self, settings: Settings) -> None:
        if not settings.jurisdiction_api_url or not settings.jurisdiction_api_key:
            raise ValueError("Jurisdiction API URL and key are required")
        self._base_url = settings.jurisdiction_api_url.rstrip("/")
        self._api_key = settings.jurisdiction_api_key

    async def search(self, query: JurisdictionQuery) -> list[JurisdictionSource]:
        async with httpx.AsyncClient(base_url=self._base_url, timeout=30) as client:
            response = await client.post(
                "/search",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json=query.model_dump(),
            )
            response.raise_for_status()
            payload = response.json()
        return [JurisdictionSource.model_validate(item) for item in payload.get("results", [])]
