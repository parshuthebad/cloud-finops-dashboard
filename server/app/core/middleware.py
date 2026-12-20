import logging
import time
from collections import defaultdict
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.services.cache import redis_client

logger = logging.getLogger("finops.api")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

_local_buckets: dict[str, list[float]] = defaultdict(list)
LOGIN_RATE_LIMIT = 10
LOGIN_WINDOW_SECONDS = 60


async def _is_login_rate_limited(client_ip: str) -> bool:
    key = f"finops:ratelimit:login:{client_ip}"
    try:
        count = await redis_client.incr(key)
        if count == 1:
            await redis_client.expire(key, LOGIN_WINDOW_SECONDS)
        return count > LOGIN_RATE_LIMIT
    except Exception:
        now = time.time()
        window = [ts for ts in _local_buckets[client_ip] if now - ts < LOGIN_WINDOW_SECONDS]
        window.append(now)
        _local_buckets[client_ip] = window
        return len(window) > LOGIN_RATE_LIMIT


class SecurityAndLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()

        if request.url.path == "/api/auth/login" and request.method == "POST":
            forwarded_for = request.headers.get("x-forwarded-for")
            client_ip = (
                forwarded_for.split(",")[0].strip()
                if forwarded_for
                else (request.client.host if request.client else "unknown")
            )
            if await _is_login_rate_limited(client_ip):
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many login attempts. Please wait 60 seconds."},
                )

        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 1)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-XSS-Protection"] = "0"

        logger.info(
            "method=%s path=%s status=%s duration_ms=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response
