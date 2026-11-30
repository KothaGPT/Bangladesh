# API service deployment

Build from the repository root with `docker build -f services/api/Dockerfile .`.
Mount a validated dataset manifest directory at `/data` and set
`BANGLADESH_DATA_DIR=/data`. For production, set `BANGLADESH_API_KEY` through
a secret manager, terminate TLS at a trusted ingress, apply rate limits, and
monitor `/readyz`. Never place secrets in compose files or commit `.env` files.
