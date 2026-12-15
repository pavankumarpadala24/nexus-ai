"""Minimal ASGI request tracing; no payloads, credentials or raw paths in logs."""
import json
import logging
from contextvars import ContextVar
from time import perf_counter
from uuid import uuid4

from starlette.datastructures import MutableHeaders

logger = logging.getLogger("nexusai.requests")
request_id = ContextVar("nexusai_request_id", default=None)


class RequestLoggingMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        trace = uuid4().hex
        token = request_id.set(trace)
        start = perf_counter()
        status = 500
        failed = False

        async def traced_send(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = trace
            await send(message)

        try:
            await self.app(scope, receive, traced_send)
        except Exception:
            failed = True
            raise
        finally:
            try:
                route = scope.get("route")
                template = getattr(route, "path", "unmatched")
                method = scope.get("method", "OTHER")
                if method not in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}:
                    method = "OTHER"
                record = {
                    "event": "http_request",
                    "request_id": trace,
                    "method": method,
                    "route": template,
                    "status_code": status,
                    "duration_ms": round((perf_counter() - start) * 1000, 3),
                    "failed": failed or status >= 500,
                }
                level = logging.ERROR if record["failed"] else logging.INFO
                logger.log(level, json.dumps(record, separators=(",", ":")))
            finally:
                request_id.reset(token)


def configure_request_logging():
    """Install one plain handler so each message is a JSON line."""
    if not any(getattr(h, "_nexus_request_handler", False) for h in logger.handlers):
        handler = logging.StreamHandler()
        handler._nexus_request_handler = True
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
