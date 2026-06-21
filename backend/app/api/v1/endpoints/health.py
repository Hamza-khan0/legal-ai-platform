from fastapi import APIRouter

from app.core.config import Settings, get_settings
from app.schemas.health import HealthResponse, IntegrationReadiness, ReadinessResponse

router = APIRouter()


def _status_from_required_values(*values: str | None) -> str:
    return "configured" if all(value for value in values) else "not_configured"


def build_readiness(settings: Settings) -> ReadinessResponse:
    integrations = {
        "postgresql_supabase": IntegrationReadiness(
            status=_status_from_required_values(settings.database_url),
            detail="DATABASE_URL is set"
            if settings.database_url
            else "DATABASE_URL is not configured",
        ),
        "redis": IntegrationReadiness(
            status=_status_from_required_values(settings.redis_url),
            detail="REDIS_URL is set" if settings.redis_url else "REDIS_URL is not configured",
        ),
        "pinecone": IntegrationReadiness(
            status=_status_from_required_values(
                settings.pinecone_api_key,
                settings.pinecone_index_name,
            ),
            detail="Pinecone API key and index name are set"
            if settings.pinecone_api_key and settings.pinecone_index_name
            else "Pinecone API key or index name is not configured",
        ),
        "openai": IntegrationReadiness(
            status=_status_from_required_values(settings.openai_api_key),
            detail="OpenAI API key is set"
            if settings.openai_api_key
            else "OpenAI API key is not configured",
        ),
        "jurisdiction_api": IntegrationReadiness(
            status=_status_from_required_values(
                settings.jurisdiction_api_url,
                settings.jurisdiction_api_key,
            ),
            detail="Jurisdiction API URL and key are set"
            if settings.jurisdiction_api_url and settings.jurisdiction_api_key
            else "Jurisdiction API URL or key is not configured",
        ),
    }

    overall_status = (
        "ok" if all(item.status == "configured" for item in integrations.values()) else "degraded"
    )
    return ReadinessResponse(
        status=overall_status,
        service=settings.service_name,
        version=settings.app_version,
        integrations=integrations,
    )


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.app_version,
    )


@router.get("/health/ready", response_model=ReadinessResponse)
async def readiness_check() -> ReadinessResponse:
    return build_readiness(get_settings())
