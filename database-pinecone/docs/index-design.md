# Pinecone Index Design

Pinecone stores vector embeddings for retrieval.

- Public legal corpora use `legal:{jurisdiction_code}:{corpus_version}` namespaces.
- Private organization matter documents use `private:{organization_id}:{matter_id}` namespaces.
- Supabase remains the relational system of record.

The index dimension and metric are configured through environment variables and verified before
use.

