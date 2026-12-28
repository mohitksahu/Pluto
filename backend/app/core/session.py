"""Request-local scope. Never derive the session from model or tool inputs."""
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import logging

from fastapi import HTTPException
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)
_session = ContextVar("pluto_session_id", default=None)


def current_session() -> str:
    sid = _session.get()
    if not sid:
        raise HTTPException(400, "X-Session-Id is required")
    return sid


@contextmanager
def session_scope(sid: str):
    if not isinstance(sid, str) or not sid.strip():
        raise ValueError("Missing session")
    token = _session.set(sid.strip())
    try:
        yield
    finally:
        _session.reset(token)


def matches(payload, point_id=None, user_id=None):
    sid = _session.get()
    if (sid and isinstance(payload, dict) and payload.get("session_id") == sid
            and (user_id is None or payload.get("user_id") == user_id)):
        return True
    logger.warning("Rejected point_id=%s session_id=%s", point_id, sid)
    return False


def cache_key(index_version: str, query: str) -> str:
    query_hash = hashlib.sha256(query.encode()).hexdigest()
    return f"{index_version}:{current_session()}:{query_hash}"


class SessionMiddleware:
    """Bind before body parsing, through sync endpoints and background tasks."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "").rstrip("/")
        if (scope["type"] != "http" or not path.startswith("/api/v1/")
                or path in {"/api/v1/models/status", "/api/v1/query/health"}):
            return await self.app(scope, receive, send)
        values = Headers(scope=scope).getlist("x-session-id")
        sid = values[0].strip() if len(values) == 1 else ""
        if not sid or len(sid) > 256 or "," in sid or not sid.isprintable():
            return await JSONResponse({"detail": "One non-empty X-Session-Id is required"},
                                      status_code=400)(scope, receive, send)

        async def private_send(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["Cache-Control"] = "private, no-store"
                headers.add_vary_header("X-Session-Id")
            await send(message)

        with session_scope(sid):
            await self.app(scope, receive, private_send)
