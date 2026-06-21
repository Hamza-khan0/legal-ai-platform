from src.client import get_pinecone_client
from src.config import PineconeSettings


def verify_index(settings: PineconeSettings) -> dict[str, str | int | bool]:
    settings.require_management_config()
    client = get_pinecone_client(settings)
    index_name = settings.pinecone_index_name
    assert index_name is not None

    description = client.describe_index(index_name)
    dimension_ok = description.dimension == settings.pinecone_dimension
    metric_ok = description.metric == settings.pinecone_metric

    return {
        "index_name": index_name,
        "dimension": description.dimension,
        "metric": description.metric,
        "dimension_ok": dimension_ok,
        "metric_ok": metric_ok,
        "ok": dimension_ok and metric_ok,
    }


if __name__ == "__main__":
    print(verify_index(PineconeSettings()))
