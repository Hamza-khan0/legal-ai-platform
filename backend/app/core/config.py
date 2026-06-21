from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Legal AI Platform"
    app_env: str = "development"
    app_version: str = "0.1.0"
    debug: bool = True

    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    frontend_url: str = "http://localhost:3000"

    database_url: str | None = None
    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    supabase_service_role_key: str | None = None
    supabase_storage_bucket: str = "legal-documents"
    supabase_jwt_audience: str = "authenticated"

    redis_url: str | None = "redis://localhost:6379/0"

    pinecone_api_key: str | None = None
    pinecone_index_name: str | None = None
    pinecone_namespace_prefix: str | None = None

    openai_api_key: str | None = None
    openai_default_model: str = Field(default="gpt-4o-mini")
    openai_embedding_model: str = Field(default="text-embedding-3-small")

    jurisdiction_api_url: str | None = None
    jurisdiction_api_key: str | None = None
    default_jurisdiction: str = "pk"

    temporary_document_ttl_seconds: int = 86400
    max_upload_size_mb: int = 25

    @property
    def service_name(self) -> str:
        return "legal-ai-backend"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_url.split(",") if origin.strip()]

    @property
    def supabase_auth_issuer(self) -> str | None:
        if not self.supabase_url:
            return None
        return f"{self.supabase_url.rstrip('/')}/auth/v1"

    @property
    def supabase_jwks_url(self) -> str | None:
        issuer = self.supabase_auth_issuer
        if not issuer:
            return None
        return f"{issuer}/.well-known/jwks.json"

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value: object) -> object:
        if isinstance(value, str) and value.lower() in {"release", "prod", "production"}:
            return False
        return value

    @field_validator("frontend_url")
    @classmethod
    def validate_frontend_url(cls, value: str) -> str:
        origins = [origin.strip() for origin in value.split(",") if origin.strip()]
        if not origins:
            raise ValueError("FRONTEND_URL must contain at least one origin")
        if "*" in origins:
            raise ValueError("FRONTEND_URL cannot contain '*' when credentialed CORS is enabled")
        invalid = [origin for origin in origins if not origin.startswith(("http://", "https://"))]
        if invalid:
            raise ValueError("FRONTEND_URL origins must start with http:// or https://")
        return ",".join(origins)

    @model_validator(mode="after")
    def validate_environment_safety(self) -> "Settings":
        if self.app_env.lower() in {"production", "prod"} and self.debug:
            raise ValueError("DEBUG must be false when APP_ENV is production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
