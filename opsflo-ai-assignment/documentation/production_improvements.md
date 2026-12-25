# Production improvements
- Authentication, per-user rate limits and request size limits at the gateway.
- PostgreSQL with Alembic migrations.
- Human review for High priority and Unknown complaints.
- A labelled evaluation set to measure classification accuracy before changing prompt or model.
- Central logs with rotation and retention; metrics for latency, errors and token use.
- Background queue for slow LLM calls, plus a circuit breaker.
