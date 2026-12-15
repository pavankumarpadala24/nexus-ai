"""Explicit human-operated MCP client. Does not mint or store credentials."""
import argparse
import asyncio
import getpass
import json
from uuid import uuid4

from fastmcp import Client
from src.mcp_servers.transaction_server import create_transaction_server


async def run(tool, arguments, token, key):
    async with Client(create_transaction_server(token, idempotency_key=key)) as client:
        result = await client.call_tool(tool, arguments)
        print(json.dumps(result.data, indent=2, default=str))
        return isinstance(result.data, dict) and result.data.get("ok") is True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--idempotency-key", help="Reuse the original key for the exact same action after an unknown outcome")
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("create")
    create.add_argument("--project", required=True)
    create.add_argument("--asset", required=True)
    create.add_argument("--description", required=True)
    review = commands.add_parser("review")
    review.add_argument("--ticket", type=int, required=True)
    review.add_argument("--stage", choices=["manager", "finance"], required=True)
    review.add_argument("--decision", choices=["approved", "rejected"], required=True)
    allocate = commands.add_parser("allocate")
    allocate.add_argument("--ticket", type=int, required=True)
    args = parser.parse_args()
    if args.action == "create":
        tool = "create_gpu_request"
        arguments = {"project_id": args.project, "asset_id": args.asset,
                     "description": args.description}
    elif args.action == "review":
        tool = "review_gpu_request"
        arguments = {"ticket_id": args.ticket, "stage": args.stage,
                     "decision": args.decision}
    else:
        tool = "allocate_gpu"
        arguments = {"ticket_id": args.ticket}
    if "ticket_id" in arguments and arguments["ticket_id"] <= 0:
        parser.error("Ticket ID must be positive")
    key = args.idempotency_key if args.idempotency_key is not None else str(uuid4())
    print("Idempotency key (save for retry):", key)
    print("Requested database action:", tool)
    print(json.dumps(arguments, indent=2))
    if input("Type YES to submit this action: ").strip() != "YES":
        print("Cancelled. No action submitted.")
        return 0
    token = getpass.getpass("Access token (hidden): ").strip()
    if not token:
        print("No token supplied. No action submitted.")
        return 1
    return 0 if asyncio.run(run(tool, arguments, token, key)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
