from fastapi import APIRouter

from app.api.v1.endpoints import (
    audit_events,
    auth,
    conversations,
    documents,
    health,
    matters,
    messages,
    organizations,
    profile,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(audit_events.router)
api_router.include_router(conversations.router)
api_router.include_router(documents.router)
api_router.include_router(health.router, tags=["health"])
api_router.include_router(matters.router)
api_router.include_router(messages.router)
api_router.include_router(organizations.router)
api_router.include_router(profile.router)
