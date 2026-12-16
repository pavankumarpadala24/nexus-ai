# NexusAI

**Local-first enterprise agentic AI and GPU resource workflows**

NexusAI is a synthetic enterprise IT prototype combining multi-agent investigation, policy retrieval, knowledge graphs and authenticated transactional operations. No real company data is required.

## Architecture

```mermaid
flowchart TD
  U[Local operator] --> UI[FastAPI dashboard / JWT RBAC]
  UI --> R[Corrective policy retrieval]
  R --> DB[(PostgreSQL + pgvector)]
  UI --> TX[Transaction API]
  TX --> DB
  CLI[Read-only CLI / Ollama] --> S[LangGraph supervisor]
  S --> P[Planner]
  P --> K[Knowledge agent / MCP]
  K --> DB
  K --> KG[RDF / SPARQL / SHACL]
  K --> V[Policy and verification agents]
  V --> C[PostgreSQL checkpoint / human report review]
  OP[Authenticated human MCP operator] --> TX
```

The LLM does not authorize or execute GPU allocations. Human report acceptance is distinct from authenticated enterprise approval.

## Features

| Area | Implementation |
| --- | --- |
| Agents | LangGraph planning, MCP tools, bounded reflection, Ollama CLI |
| Retrieval | BGE embeddings, pgvector, BM25, reciprocal rank fusion, cross-encoder reranking, corrective retrieval and abstention |
| Knowledge graph | RDF, SPARQL, SHACL |
| Persistence | PostgreSQL checkpoints and human report review |
| Security | RS256 JWT verification, database identities, scoped RBAC |
| Transactions | Manager and finance approval, atomic allocation, audit records, idempotency |
| UI | FastAPI-served HTML/CSS/JS dashboard |
| Quality | Pytest, API request logging and GitHub Actions configuration |

## Run

See [local container deployment](docs/deployment.md) for the isolated Docker Compose environment, including demo credentials and startup checks. The existing host-based installation uses Python 3.15.2, PostgreSQL 17/pgvector and Ollama. With the database seeded, policies indexed, and local demo JWT public key configured, run `python -m uvicorn src.api.dashboard_app:app --host 127.0.0.1 --port 8000 --no-access-log`. See [observability](docs/observability.md) for API logging.

## Tests and evaluation

```bash
python -m pytest tests/ -q --disable-warnings
python -m evaluation.compare_retrievers
python -m evaluation.evaluate_corrective
```

The last confirmed pre-dashboard local run passed 114 tests in 18.74 seconds. Dashboard tests and container/hosted CI results should be recorded after verification. Retrieval metrics are stored under `evaluation/`; the corpus and evaluation questions are small and synthetic. See [portfolio evidence](docs/portfolio.md).

## Security and limitations

Local development only. Do not publish private keys, tokens or `.env` files. Demo identity issuance is not production OAuth/OIDC. The verifier is not a formal authorization mechanism. Live LLM tool reliability, deployment, and hosted CI require separate verification. No claim of production readiness is made.

## Application Screenshots

### Enterprise Dashboard

![NexusAI Dashboard](docs/screenshots/dashboard.png)

### Completed GPU Allocation

![Completed Request](docs/screenshots/completed-request.png)

### Transaction Audit History

![Audit History](docs/screenshots/audit-history.png)

