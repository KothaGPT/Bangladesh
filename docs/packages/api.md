# bangladesh-api

FastAPI read-only service backed by the local dataset registry. Configure
`BANGLADESH_DATA_DIR` for an external manifest directory. Set
`BANGLADESH_API_KEY` to protect `/v1/*` endpoints; `/healthz`, `/readyz`, and
OpenAPI docs remain public. Set `BANGLADESH_CORS_ORIGINS` to exact allowed
origins. API key auth is optional and does not replace TLS, gateway rate limits,
monitoring, backups, or operational security.
