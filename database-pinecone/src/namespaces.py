import re
from uuid import UUID

JURISDICTION_NAMESPACE_PATTERN = re.compile(r"^legal:[a-z0-9-]{2,16}:[A-Za-z0-9._-]{1,64}$")
PRIVATE_NAMESPACE_PATTERN = re.compile(
    r"^private:"
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}:"
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)


def jurisdiction_namespace(*, jurisdiction_code: str, corpus_version: str) -> str:
    if ":" in jurisdiction_code or ":" in corpus_version:
        raise ValueError("namespace components must not contain ':'")
    namespace = f"legal:{jurisdiction_code.lower()}:{corpus_version}"
    if not JURISDICTION_NAMESPACE_PATTERN.fullmatch(namespace):
        raise ValueError("jurisdiction namespace components are invalid")
    return namespace


def private_matter_namespace(*, organization_id: UUID, matter_id: UUID) -> str:
    return f"private:{organization_id}:{matter_id}"


def is_public_legal_namespace(namespace: str) -> bool:
    return bool(JURISDICTION_NAMESPACE_PATTERN.fullmatch(namespace))


def is_private_matter_namespace(namespace: str) -> bool:
    return bool(PRIVATE_NAMESPACE_PATTERN.fullmatch(namespace))
