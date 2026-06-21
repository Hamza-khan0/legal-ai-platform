# Metadata Schema

Legal chunks use the `LegalChunkMetadata` Pydantic contract in `src/schemas.py`.

The contract is country-agnostic and supports legislation, regulations, case law, court rules,
private matter documents, agreements, pleadings, notices, and other source types. Case law records
require `decision_date` and `court`; legislation, regulations, and court rules require
`effective_from`; private matter documents do not require `corpus_version`.
