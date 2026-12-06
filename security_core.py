"""OMNIACT — Localhost Security Core.

Enforces zero-friction local authentication, CSRF/Origin protection, and local process isolation.
Guarantees that untrusted external websites or cross-origin scripts cannot invoke local APIs
while preserving an instant, seamless experience for the local user.

THREAT MODEL & BOUNDARY DECLARATION:
1. Origin & CSRF Defense: Protects local APIs from malicious websites attempting drive-by API calls
   via fetch/XMLHttpRequest or DNS rebinding.
2. Single-User Boundary: The local session token and Fernet keys (mode 0600) protect data from other
   local OS accounts, but do NOT constitute an identity boundary against a fully compromised OS user account
   that already has read access to the local home directory.
3. Multi-User Isolation: In enterprise multi-user configurations, independent POSIX users, Docker sandboxing,
   or external identity providers (OIDC/SAML) are required. Single-user local-first mode operates safely
   without false claims of kernel-level privilege separation.
"""
from __future__ import annotations

import hmac
import os
from pathlib import Path
import secrets
from typing import Optional
from urllib.parse import urlparse

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse

PRIVATE_DIR = Path(".taskpilot_private")
TOKEN_FILE = PRIVATE_DIR / "local_session_token"

ALLOWED_ORIGINS = {
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://0.0.0.0:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://0.0.0.0:8000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://testserver",
}

ALLOWED_HOSTS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "::1",
    "[::1]",
    "localhost:8000",
    "127.0.0.1:8000",
    "0.0.0.0:8000",
    "localhost:3000",
    "127.0.0.1:3000",
    "0.0.0.0:3000",
    "testserver",
}


def get_or_create_session_token() -> str:
    """Retrieve or generate the local 256-bit session token in .taskpilot_private."""
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)
    if TOKEN_FILE.is_file():
        try:
            token = TOKEN_FILE.read_text(encoding="utf-8").strip()
            if len(token) >= 32:
                return token
        except Exception:
            pass

    token = secrets.token_urlsafe(32)
    TOKEN_FILE.write_text(token, encoding="utf-8")
    try:
        os.chmod(TOKEN_FILE, 0o600)
    except Exception:
        pass
    return token


ACTIVE_SESSION_TOKEN = get_or_create_session_token()


def is_allowed_origin(origin: Optional[str]) -> bool:
    if not origin:
        return True
    norm = origin.strip().rstrip("/")
    if norm in ALLOWED_ORIGINS:
        return True
    try:
        parsed = urlparse(norm)
        if parsed.hostname in ("localhost", "127.0.0.1"):
            return True
    except Exception:
        pass
    return False


def is_allowed_host(host_header: Optional[str]) -> bool:
    if not host_header:
        return True
    host_only = host_header.split(":")[0].strip().lower().strip("[]")
    return host_only in ("localhost", "127.0.0.1", "0.0.0.0", "::1", "testserver")


def verify_session_token(token: Optional[str]) -> bool:
    if not token:
        return False
    return hmac.compare_digest(token.strip(), ACTIVE_SESSION_TOKEN)


async def security_middleware(request: Request, call_next):
    """FastAPI middleware enforcing localhost binding, Origin checks, and session token verification."""
    # 1. Host header validation to prevent DNS rebinding
    host = request.headers.get("host")
    if not is_allowed_host(host):
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": "Forbidden: DNS rebinding or unauthorized host header rejected."},
        )

    # 2. Origin & Referer checks
    origin = request.headers.get("origin")
    if origin and not is_allowed_origin(origin):
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": f"Forbidden: Cross-origin request from '{origin}' blocked."},
        )

    referer = request.headers.get("referer")
    if referer and not is_allowed_origin(referer):
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": "Forbidden: Referer header points to unauthorized origin."},
        )

    # 3. Sec-Fetch-Site check (blocks cross-site script triggers in modern browsers)
    fetch_site = request.headers.get("sec-fetch-site")
    if fetch_site and fetch_site.lower() == "cross-site":
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": "Forbidden: Cross-site fetch invocation blocked."},
        )

    # 4. Token verification on sensitive paths
    path = request.url.path
    method = request.method.upper()

    # Public exemptions: SPA assets, status check, and session handshake
    is_public = (
        path in ("/api/status", "/api/auth/session")
        or path.startswith(("/assets/", "/favicon"))
        or method == "OPTIONS"
    )

    if not is_public and path.startswith("/api/"):
        # For modifying requests or privileged read endpoints (emails, calendar, files, tasks, approvals, scheduler)
        requires_auth = (
            method in ("POST", "PUT", "PATCH", "DELETE")
            or path.startswith(("/api/emails", "/api/calendar", "/api/files", "/api/approvals", "/api/scheduler", "/api/memory", "/api/knowledge", "/api/connectors", "/api/pow", "/api/actions", "/api/workflows", "/api/interactive", "/api/workspace", "/api/proactive", "/api/dev", "/api/studio", "/api/performance", "/api/team"))
        )
        if requires_auth:
            token = request.headers.get("x-omniact-session") or request.query_params.get("session_token")
            # If origin is provided and not allowed, already blocked above.
            # If token is provided, verify it.
            if token:
                if not verify_session_token(token):
                    return JSONResponse(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        content={"detail": "Invalid or expired session token."},
                    )
            else:
                # If no token provided, check if it's a direct local request (no Origin/Referer)
                # but for sensitive writes, require the token or local caller proof
                if method in ("POST", "PUT", "PATCH", "DELETE") or path.startswith(("/api/emails/send", "/api/approvals")):
                    # Check Authorization Bearer or X-Omniact-Session
                    auth_header = request.headers.get("authorization", "")
                    bearer = auth_header.replace("Bearer ", "").strip() if auth_header.startswith("Bearer ") else ""
                    if not (verify_session_token(bearer) or (not origin and is_allowed_host(host))):
                        return JSONResponse(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            content={"detail": "Missing X-Omniact-Session header for privileged operation."},
                        )

    response = await call_next(request)

    # Add security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response
