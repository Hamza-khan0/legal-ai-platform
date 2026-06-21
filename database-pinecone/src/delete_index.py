from src.client import get_pinecone_client
from src.config import PineconeSettings


def delete_index(settings: PineconeSettings) -> str:
    settings.require_management_config()
    if not settings.pinecone_confirm_delete:
        raise RuntimeError("Refusing deletion unless PINECONE_CONFIRM_DELETE=true")

    client = get_pinecone_client(settings)
    index_name = settings.pinecone_index_name
    assert index_name is not None
    client.delete_index(index_name)
    return f"Index {index_name} deleted"


if __name__ == "__main__":
    print(delete_index(PineconeSettings()))
