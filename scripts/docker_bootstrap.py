"""Initialize only the dedicated Compose synthetic database, never a host database."""
import os
import subprocess
import sys
from pathlib import Path

EXPECTED = "postgresql://nexus_demo:nexus-local-only@db:5432/nexus_demo"
ROOT = Path(__file__).resolve().parents[1]


def sql(*args, capture=False):
    # psql uses its standard connection environment; no URL in command arguments.
    env = dict(os.environ, PGHOST="db", PGPORT="5432", PGUSER="nexus_demo",
               PGPASSWORD="nexus-local-only", PGDATABASE="nexus_demo")
    result = subprocess.run(["psql", "-X", "-v", "ON_ERROR_STOP=1", *args],
                            cwd=ROOT, env=env, check=True, text=True,
                            capture_output=capture)
    return result.stdout.strip() if capture else None


def scalar(query):
    return sql("-Atc", query, capture=True)


def main():
    if os.environ.get("NEXUS_DOCKER_DEMO") != "1" or os.environ.get("DATABASE_URL") != EXPECTED:
        raise SystemExit("Refusing initialization outside the dedicated Compose database")
    sql("-c", "CREATE EXTENSION IF NOT EXISTS vector;")
    if scalar("SELECT to_regclass('public.employees') IS NOT NULL") == "f":
        sql("-f", "src/database/schema.sql")
    if scalar("SELECT count(*) FROM employees WHERE id='E001'") == "0":
        candidates = ["src/database/seed.sql", "src/database/seed_data.sql", "data/seed.sql", "data/seed_data.sql"]
        seed = next((p for p in candidates if (ROOT / p).is_file()), None)
        if seed is None:
            raise SystemExit("Original synthetic seed SQL not found. Add it to the repository or update candidates in scripts/docker_bootstrap.py.")
        sql("-f", seed)
    if scalar("SELECT count(*) FROM employees WHERE id IN ('E001','E002','E003','E004','E005')") != "5":
        raise SystemExit("Synthetic employee seed incomplete")
    for name in ("rag_schema", "auth_schema", "transaction_schema", "idempotency_schema"):
        sql("-f", f"src/database/{name}.sql")
    subprocess.run([sys.executable, "-m", "src.memory.checkpoints"], cwd=ROOT, check=True)
    if scalar("SELECT count(*) FROM document_chunks") == "0":
        subprocess.run([sys.executable, "-m", "src.rag.ingestion"], cwd=ROOT, check=True)
    if scalar("SELECT count(*) FROM document_chunks") == "0":
        raise SystemExit("Policy ingestion produced no chunks")
    print("Compose demo database ready.", flush=True)


if __name__ == "__main__":
    main()
