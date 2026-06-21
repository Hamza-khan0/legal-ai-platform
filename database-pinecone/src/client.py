from typing import Any

from src.config import PineconeSettings


def get_pinecone_client(settings: PineconeSettings) -> Any:
    settings.require_management_config()
    try:
        from pinecone import Pinecone
    except ImportError as exc:
        raise RuntimeError("Install the pinecone package before managing indexes") from exc

    return Pinecone(api_key=settings.pinecone_api_key)
