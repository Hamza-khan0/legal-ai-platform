from datetime import date
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator


class DocumentType(StrEnum):
    legislation = "legislation"
    regulation = "regulation"
    case_law = "case_law"
    court_rule = "court_rule"
    private_matter_document = "private_matter_document"
    agreement = "agreement"
    pleading = "pleading"
    notice = "notice"
    other = "other"


class VerificationStatus(StrEnum):
    unverified = "unverified"
    source_verified = "source_verified"
    human_reviewed = "human_reviewed"


class LegalChunkMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    jurisdiction_code: str = Field(min_length=2, max_length=16)
    subjurisdiction_code: str | None = Field(default=None, max_length=32)
    document_type: DocumentType
    title: str = Field(min_length=1)
    short_title: str | None = Field(default=None, max_length=256)
    language: str = Field(min_length=2, max_length=16)
    source_url: HttpUrl | None = None
    official_citation: str | None = Field(default=None, max_length=256)
    provision_number: str | None = Field(default=None, max_length=128)
    court: str | None = Field(default=None, max_length=256)
    decision_date: date | None = None
    effective_from: date | None = None
    effective_until: date | None = None
    status: str = Field(min_length=1, max_length=64)
    verification_status: VerificationStatus = VerificationStatus.unverified
    content_hash: str = Field(min_length=32, max_length=128)
    corpus_version: str | None = Field(default=None, min_length=1, max_length=64)
    page_start: int | None = Field(default=None, ge=1)
    page_end: int | None = Field(default=None, ge=1)

    @field_validator("jurisdiction_code", "subjurisdiction_code", "language", mode="after")
    @classmethod
    def normalize_codes(cls, value: str | None) -> str | None:
        return value.lower() if value else value

    @field_validator("corpus_version", "chunk_id", "document_id")
    @classmethod
    def reject_namespace_separators(cls, value: str) -> str:
        if ":" in value:
            raise ValueError("metadata identifiers must not contain namespace separators")
        return value

    @model_validator(mode="after")
    def validate_document_specific_fields(self) -> "LegalChunkMetadata":
        public_corpus_types = {
            DocumentType.legislation,
            DocumentType.regulation,
            DocumentType.case_law,
            DocumentType.court_rule,
        }
        if self.document_type in public_corpus_types and not self.corpus_version:
            raise ValueError("public corpus metadata requires corpus_version")
        if self.document_type == DocumentType.case_law:
            if not self.decision_date:
                raise ValueError("case law metadata requires decision_date")
            if not self.court:
                raise ValueError("case law metadata requires court")
        if self.document_type in {
            DocumentType.legislation,
            DocumentType.regulation,
            DocumentType.court_rule,
        }:
            if not self.effective_from:
                raise ValueError("legislation, regulations, and court rules require effective_from")
            if self.effective_until and self.effective_until < self.effective_from:
                raise ValueError("effective_until cannot be before effective_from")
        if self.document_type == DocumentType.private_matter_document and self.official_citation:
            raise ValueError("private matter documents must not use official_citation")
        if self.page_start and self.page_end and self.page_end < self.page_start:
            raise ValueError("page_end cannot be before page_start")
        return self

    @property
    def is_private_matter_document(self) -> bool:
        return self.document_type == DocumentType.private_matter_document


def metadata_to_pinecone(metadata: LegalChunkMetadata) -> dict[str, Any]:
    return metadata.model_dump(mode="json", exclude_none=True)
