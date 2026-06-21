from datetime import date
from uuid import UUID

import pytest

from ingestion.pipeline import validate_namespace_for_metadata
from src.namespaces import jurisdiction_namespace, private_matter_namespace
from src.schemas import DocumentType, LegalChunkMetadata


def test_public_namespace_rejects_private_matter_metadata() -> None:
    namespace = jurisdiction_namespace(jurisdiction_code="pk", corpus_version="v1")
    metadata = LegalChunkMetadata(
        chunk_id="private-1",
        document_id="private-doc",
        jurisdiction_code="pk",
        document_type=DocumentType.private_matter_document,
        title="Client supplied document",
        language="en",
        status="uploaded",
        content_hash="d" * 64,
    )

    with pytest.raises(ValueError, match="private matter documents"):
        validate_namespace_for_metadata(namespace=namespace, metadata_items=[metadata])


def test_private_namespace_rejects_public_corpus_metadata() -> None:
    namespace = private_matter_namespace(
        organization_id=UUID("00000000-0000-0000-0000-000000000001"),
        matter_id=UUID("00000000-0000-0000-0000-000000000002"),
    )
    metadata = LegalChunkMetadata(
        chunk_id="public-1",
        document_id="public-doc",
        jurisdiction_code="pk",
        document_type=DocumentType.regulation,
        title="Public source document",
        language="en",
        effective_from=date(2024, 1, 1),
        status="active",
        verification_status="source_verified",
        content_hash="e" * 64,
        corpus_version="v1",
    )

    with pytest.raises(ValueError, match="public jurisdiction documents"):
        validate_namespace_for_metadata(namespace=namespace, metadata_items=[metadata])
