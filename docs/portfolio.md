# NexusAI — portfolio evidence

## Project summary

NexusAI is a local-first enterprise IT workflow prototype using synthetic employee and GPU inventory data. It combines read-only LangGraph investigation, MCP tool discovery, PostgreSQL/pgvector retrieval, RDF knowledge graphs and separately authorized transaction services.

## Verified evidence (reported local run)

- 114 automated tests passed in 18.74 seconds before the dashboard phase.
- Phase 11: 94 tests passed in 17.18 seconds, including idempotency and transaction recovery coverage.
- Dashboard implementation committed as `a4d2d41`; its new integration tests require confirmation.
- Retrieval smoke evaluation: six questions across three policies; dense retrieval and reranked hybrid retrieval achieved MRR@3 of 1.0. This small synthetic set is not a general quality benchmark.
- Additional measured corrective retrieval results are in `evaluation/corrective_results.json`. Inspect the file before quoting any metrics.

## Suggested demo

1. Launch the dashboard locally and sign in using a synthetic employee.
2. Show inventory, assigned projects and corrective policy citations; ask an unrelated question to demonstrate abstention.
3. In the disposable demo database, submit a GPU request, review it as manager and finance manager, then allocate as admin and inspect audit history.
4. Show test output, CI results (only if actually successful), and the persistent human-review CLI. Verify live model tool calls separately before claiming live autonomous execution.

## Resume bullets (adjust only after verifying final results)

- Built a local-first enterprise agentic AI prototype using Python, LangGraph, FastMCP, PostgreSQL/pgvector and RDF/SPARQL, integrating policy retrieval and bounded multi-agent review.
- Implemented JWT verification, database-backed RBAC, manager/finance approval enforcement, atomic idempotency, audit logging and concurrent allocation protection; validated the backend with 114 locally passing automated tests before dashboard integration.
- Developed corrective retrieval with citation validation and abstention, persistent workflow checkpoints and a role-scoped FastAPI dashboard; configured GitHub Actions and a local Docker Compose deployment.

Do not claim a production deployment, hosted CI success, real enterprise customers, external OAuth integration, a particular latency improvement, or reliable live LLM tool execution unless independently verified.
