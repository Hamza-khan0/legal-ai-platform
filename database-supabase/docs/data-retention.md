# Data Retention

Retention windows are deferred until product policy is finalized.

Initial principles:

- Private uploaded documents and extracted text should be deletable at matter or organization scope.
- Temporary processing state belongs in Redis and should honor backend TTL configuration.
- Audit events may require longer retention depending on jurisdiction and client policy.

