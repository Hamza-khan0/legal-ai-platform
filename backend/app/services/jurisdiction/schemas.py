from pydantic import BaseModel, Field, HttpUrl


class JurisdictionSource(BaseModel):
    source_id: str
    title: str
    source_url: HttpUrl | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class JurisdictionQuery(BaseModel):
    jurisdiction_code: str
    query: str
    filters: dict[str, str] | None = None
