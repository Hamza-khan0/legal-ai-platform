# Namespace Strategy

Public legal material and private matter material must never share a namespace.

```text
legal:{jurisdiction_code}:{corpus_version}
private:{organization_id}:{matter_id}
```

Private matter data must not be added to a global legal namespace.

Validation helpers reject private matter metadata in `legal:*` namespaces and reject public corpus
metadata in `private:*` namespaces.
