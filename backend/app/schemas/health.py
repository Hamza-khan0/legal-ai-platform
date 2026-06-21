from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class IntegrationReadiness(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    detail: str


class ReadinessResponse(HealthResponse):
    integrations: dict[str, IntegrationReadiness]
