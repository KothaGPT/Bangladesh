# bangladesh-api

FastAPI read-only service backed by the local dataset registry. Configure
`BANGLADESH_DATA_DIR` for an external manifest directory. Set
`BANGLADESH_API_KEY` to protect `/v1/*` endpoints; `/healthz`, `/readyz`, and
OpenAPI docs remain public. Set `BANGLADESH_CORS_ORIGINS` to exact allowed
origins. Set `BANGLADESH_RATE_LIMIT` to `requests:window_seconds` (for example
`600:60`) to enable an optional in-process fixed-window rate limiter that
returns `429` with a `Retry-After` header; it is per-process defense in depth
and does not coordinate across replicas. API key auth and the in-process
limiter are optional and do not replace TLS, distributed gateway rate limits,
monitoring, backups, or operational security.
