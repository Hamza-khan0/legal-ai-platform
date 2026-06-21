from dataclasses import dataclass

from src.namespaces import is_private_matter_namespace, is_public_legal_namespace
from src.schemas import LegalChunkMetadata


@dataclass(frozen=True)
class IngestionPlan:
    namespace: str
    chunk_count: int


def build_ingestion_plan(*, namespace: str, chunk_count: int) -> IngestionPlan:
    if not (is_public_legal_namespace(namespace) or is_private_matter_namespace(namespace)):
        raise ValueError("namespace must be either public jurisdiction or private matter scoped")
    return IngestionPlan(namespace=namespace, chunk_count=chunk_count)


def validate_namespace_for_metadata(
    *,
    namespace: str,
    metadata_items: list[LegalChunkMetadata],
) -> None:
    if is_public_legal_namespace(namespace):
        if any(item.is_private_matter_document for item in metadata_items):
            raise ValueError(
                "private matter documents cannot be written to a public legal namespace"
            )
        return
    if is_private_matter_namespace(namespace):
        if any(not item.is_private_matter_document for item in metadata_items):
            raise ValueError(
                "public jurisdiction documents cannot be written to a private namespace"
            )
        return
    raise ValueError("namespace must be either public jurisdiction or private matter scoped")
