from pinecone import ServerlessSpec

from src.client import get_pinecone_client
from src.config import PineconeSettings


def create_index_if_missing(settings: PineconeSettings) -> str:
    settings.require_management_config()
    client = get_pinecone_client(settings)
    index_name = settings.pinecone_index_name
    assert index_name is not None

    existing_names = [index.name for index in client.list_indexes()]
    if index_name in existing_names:
        return f"Index {index_name} already exists"

    client.create_index(
        name=index_name,
        dimension=settings.pinecone_dimension,
        metric=settings.pinecone_metric,
        spec=ServerlessSpec(cloud=settings.pinecone_cloud, region=settings.pinecone_region),
    )
    return f"Index {index_name} created"


if __name__ == "__main__":
    print(create_index_if_missing(PineconeSettings()))
