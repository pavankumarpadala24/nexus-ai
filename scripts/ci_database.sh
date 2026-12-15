#!/usr/bin/env bash
# Only for disposable CI database, never the local development database.
set -euo pipefail
if [[ "${GITHUB_ACTIONS:-}" != true || "${NEXUS_CI:-}" != 1 || "${DATABASE_URL:-}" != 'postgresql://nexus_ci:ci-only-password@127.0.0.1:5432/nexus_ci' ]]; then
  echo 'Refusing database initialization outside the isolated CI environment.' >&2
  exit 1
fi
sql() { psql "$DATABASE_URL" -v ON_ERROR_STOP=1 "$@"; }
sql -c 'CREATE EXTENSION IF NOT EXISTS vector;'
sql -f src/database/schema.sql
if [[ "$(sql -Atc "SELECT count(*) FROM employees WHERE id='E001'")" == 0 ]]; then
  seed=''
  for candidate in src/database/seed.sql src/database/seed_data.sql data/seed.sql data/seed_data.sql; do
    if [[ -f "$candidate" ]]; then seed="$candidate"; break; fi
  done
  if [[ -z "$seed" ]]; then
    echo 'Seed SQL not located. Set the seed path in scripts/ci_database.sh to the actual repository synthetic seed file.' >&2
    exit 1
  fi
  sql -f "$seed"
fi
for migration in rag_schema auth_schema transaction_schema idempotency_schema; do
  sql -f "src/database/${migration}.sql"
done
python -m src.memory.checkpoints
python -m src.rag.ingestion
