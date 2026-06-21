from datetime import date
from uuid import UUID

import pytest
from pydantic import ValidationError

from src.namespaces import jurisdiction_namespace, private_matter_namespace
from src.schemas import DocumentType, LegalChunkMetadata


def test_valid_statute_metadata_contract() -> None:
    metadata = LegalChunkMetadata(
        chunk_id="doc-1-chunk-1",
        document_id="doc-1",
        jurisdiction_code="PK",
        document_type=DocumentType.legislation,
        title="Source controlled title",
        language="en",
        effective_from=date(2024, 1, 1),
        status="active",
        verification_status="source_verified",
        content_hash="a" * 64,
        corpus_version="v1",
        page_start=1,
        page_end=2,
    )

    assert metadata.jurisdiction_code == "pk"


def test_case_law_requires_decision_date_and_court() -> None:
    with pytest.raises(ValidationError):
        LegalChunkMetadata(
            chunk_id="judgment-1-chunk-1",
            document_id="judgment-1",
            jurisdiction_code="pk",
            document_type=DocumentType.case_law,
            title="Judgment title",
            language="en",
            status="active",
            content_hash="b" * 64,
            corpus_version="v1",
        )


def test_private_matter_document_does_not_require_corpus_version() -> None:
    metadata = LegalChunkMetadata(
        chunk_id="private-doc-1-chunk-1",
        document_id="private-doc-1",
        jurisdiction_code="pk",
        document_type=DocumentType.private_matter_document,
        title="Client supplied document",
        language="en",
        status="uploaded",
        content_hash="c" * 64,
    )

    assert metadata.corpus_version is None


def test_namespace_helpers_keep_public_and_private_separate() -> None:
    assert jurisdiction_namespace(jurisdiction_code="PK", corpus_version="v1") == "legal:pk:v1"
    assert private_matter_namespace(
        organization_id=UUID("00000000-0000-0000-0000-000000000001"),
        matter_id=UUID("00000000-0000-0000-0000-000000000002"),
    ) == ("private:00000000-0000-0000-0000-000000000001:00000000-0000-0000-0000-000000000002")
