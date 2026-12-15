import asyncio
import os

from dotenv import load_dotenv
from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver
)


def database_url():
    load_dotenv()
    return os.getenv("DATABASE_URL", "dbname=nexus_ai")


async def initialize_checkpoints():

    async with AsyncPostgresSaver.from_conn_string(
        database_url()
    ) as saver:

        await saver.setup()

    print("PostgreSQL checkpoint tables initialized.")


if __name__ == "__main__":
    asyncio.run(initialize_checkpoints())
