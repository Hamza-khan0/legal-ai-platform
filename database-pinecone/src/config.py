from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class PineconeSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    pinecone_api_key: str | None = None
    pinecone_index_name: str | None = None
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"
    pinecone_dimension: int = Field(default=1536, gt=0)
    pinecone_metric: str = "cosine"
    pinecone_confirm_delete: bool = False

    def require_management_config(self) -> None:
        missing = [
            name
            for name, value in {
                "PINECONE_API_KEY": self.pinecone_api_key,
                "PINECONE_INDEX_NAME": self.pinecone_index_name,
            }.items()
            if not value
        ]
        if missing:
            raise ValueError(f"Missing required Pinecone configuration: {', '.join(missing)}")
