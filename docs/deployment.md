# Local container deployment

This is a **synthetic, local-only demo**, not a hardened production deployment. The Compose database is separate from the existing macOS PostgreSQL database, and only the HTTP API is published, on loopback port 8080. The static database password is deliberately scoped to the isolated development network. Do not expose these services to the Internet.

## Prerequisites

- Docker Desktop or another Docker Engine with Compose v2.
- Existing Python 3.15.2 virtual environment for the local demo token utility.
- Original synthetic seed SQL tracked in the repository (see `scripts/docker_bootstrap.py`).
- Enough disk and memory for Torch, the embedding model and PostgreSQL. Initial image builds and model downloads require network access. Linux wheel availability must be verified on the target architecture.

## Start

From the repository root with the existing virtual environment active:

```bash
python scripts/demo_auth.py init
mkdir -p .docker-demo
cp "$HOME/.nexusai-demo-auth/public.pem" .docker-demo/public.pem
chmod 644 .docker-demo/public.pem
docker compose config --quiet
docker compose up --build -d
docker compose ps -a
```

Only the public verification key is copied; never copy the private key into the repository or image. Open http://127.0.0.1:8080 and obtain a synthetic employee token with `python scripts/demo_auth.py token employee | pbcopy`. Paste into the dashboard; the token expires after 15 minutes. Other local demo roles are `manager`, `finance`, `admin`, `employee2`, and `manager2`. Keep tokens private. The demo issuer is not an OAuth login provider.

## Verify and diagnose

```bash
curl -fsS http://127.0.0.1:8080/health
docker compose logs --tail=80 bootstrap api
```

A health response establishes HTTP availability, not end-to-end readiness. Use the browser to verify authentication, policy search and scoped ticket views. For a clean test database use a separate Compose project (do not run tests after changing seed assets in a demo):

```bash
docker compose -p nexusai-test run --rm api python -m pytest tests/ -q --disable-warnings
docker compose -p nexusai-test down
```

Compose `run` does not publish service ports by default. This test project has its own database volume; use an unused project name for a fresh database. The same public key file must exist before running it. The regular demo database is not touched by this command.

## Stop

`docker compose down` stops services and retains volumes. Do not add `-v` unless you deliberately intend to delete that project's synthetic database and model cache.

## Scope and limitations

The dashboard and policy retrieval run in Compose. The existing live LangGraph/Ollama CLI remains on the host; the Compose stack does not start an Ollama service or expose write tools to the LLM. The bootstrap skips base schema setup when the employees table exists and skips ingestion when chunks already exist. For policy updates run ingestion explicitly in the target environment. This setup is not a general migration manager. Production deployment would need TLS, managed identity/OIDC, secrets management, database least privilege, backup and monitoring, dependency review and a separate security review. Docker build/start and hosted CI must be verified independently.
