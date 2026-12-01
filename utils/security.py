import time
import re
from collections import defaultdict, deque


class RateLimiter:
    """In-memory sliding-window rate limiter per client IP."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits = defaultdict(deque)

    def is_allowed(self, key: str) -> bool:
        now = time.monotonic()
        q = self._hits[key]
        cutoff = now - self.window_seconds
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True

    def reset(self, key: str):
        self._hits.pop(key, None)


login_limiter = RateLimiter(max_requests=5, window_seconds=300)
kiosk_limiter = RateLimiter(max_requests=40, window_seconds=60)


def get_client_ip(request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def validate_base64_image(image_str: str, max_bytes: int = 5 * 1024 * 1024) -> tuple[bool, str]:
    if not isinstance(image_str, str) or not image_str:
        return False, "Missing image data."
    # Base64 expands by ~4/3
    if len(image_str) > int(max_bytes * 1.4):
        return False, "Image payload too large (max 5MB)."
    if "," in image_str:
        header, _ = image_str.split(",", 1)
        if not re.match(r"^data:image/(jpeg|jpg|png|webp);base64$", header.strip(), re.IGNORECASE):
            return False, "Unsupported image format."
    return True, "OK"


def sanitize_csv_cell(value) -> str:
    """Prevent CSV formula injection (CWE-1236) in Excel/Sheets."""
    s = "" if value is None else str(value)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


def apply_security_headers(response, path: str):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
    return response
