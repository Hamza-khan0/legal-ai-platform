from dataclasses import dataclass
from urllib.parse import quote

import httpx


@dataclass(frozen=True)
class SupabaseStorageSettings:
    supabase_url: str
    service_role_key: str


class SupabaseObjectStorage:
    def __init__(self, settings: SupabaseStorageSettings) -> None:
        self._settings = settings

    def _headers(self) -> dict[str, str]:
        return {
            "apikey": self._settings.service_role_key,
            "authorization": f"Bearer {self._settings.service_role_key}",
        }

    def _object_url(self, bucket: str, path: str) -> str:
        encoded_path = "/".join(quote(part, safe="") for part in path.split("/"))
        return f"{self._settings.supabase_url.rstrip('/')}/storage/v1/object/{bucket}/{encoded_path}"

    async def put_object(
        self,
        *,
        bucket: str,
        path: str,
        content: bytes,
        content_type: str,
    ) -> None:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self._object_url(bucket, path),
                headers={**self._headers(), "content-type": content_type, "x-upsert": "false"},
                content=content,
            )
            response.raise_for_status()

    async def delete_object(self, *, bucket: str, path: str) -> None:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.delete(self._object_url(bucket, path), headers=self._headers())
            if response.status_code not in {200, 204, 404}:
                response.raise_for_status()

    async def create_signed_url(self, *, bucket: str, path: str, expires_in: int) -> str:
        encoded_path = "/".join(quote(part, safe="") for part in path.split("/"))
        url = f"{self._settings.supabase_url.rstrip('/')}/storage/v1/object/sign/{bucket}/{encoded_path}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                url,
                headers={**self._headers(), "content-type": "application/json"},
                json={"expiresIn": expires_in},
            )
            response.raise_for_status()
            payload = response.json()
        signed_url = str(payload.get("signedURL") or payload.get("signedUrl") or "")
        if signed_url.startswith("/"):
            return f"{self._settings.supabase_url.rstrip()}{signed_url}"
        return signed_url
