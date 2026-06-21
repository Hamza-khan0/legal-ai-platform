import json
from typing import Any

from redis.asyncio import Redis

from app.core.config import Settings
from app.services.memory.interface import TemporaryMemoryStore


class RedisTemporaryMemoryStore(TemporaryMemoryStore):
    def __init__(self, settings: Settings) -> None:
        if not settings.redis_url:
            raise ValueError("REDIS_URL is not configured")
        self._client: Redis = Redis.from_url(settings.redis_url, decode_responses=True)

    async def set_json(self, *, key: str, value: dict[str, object], ttl_seconds: int) -> None:
        await self._client.set(key, json.dumps(value), ex=ttl_seconds)

    async def get_json(self, *, key: str) -> dict[str, object] | None:
        raw_value = await self._client.get(key)
        if raw_value is None:
            return None
        parsed: Any = json.loads(raw_value)
        if not isinstance(parsed, dict):
            raise ValueError("Stored temporary memory value is not a JSON object")
        return parsed

    async def delete(self, *, key: str) -> None:
        await self._client.delete(key)
