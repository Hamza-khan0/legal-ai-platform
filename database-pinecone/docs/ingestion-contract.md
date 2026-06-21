# Ingestion Contract

Ingestion is intentionally deferred. Future ingestion jobs must:

- validate metadata before upsert;
- hash source content;
- embed through backend-approved providers;
- preserve namespace separation;
- avoid adding real legal data to source control.

