"""Private, expiring call links: /call/<application id>?k=<expiry>.<signature>.

The candidate can take (or resume) the screening call from this link until it expires. The
signature is an HMAC of the application id and the expiry, keyed from the server's LiveKit API
secret, so no extra secret is needed and the link cannot be forged or extended.
"""

import hashlib
import hmac
import time
from datetime import datetime
from typing import Literal

LINK_DAYS = 7  # how long after applying the call link works
_LABEL = b"aria-call-link-v1"


def _key(secret: str) -> bytes:
    if not secret:
        raise ValueError("no server secret configured for call links")
    return hmac.new(secret.encode(), _LABEL, hashlib.sha256).digest()


def _sign(secret: str, application_id: str, expires: int) -> str:
    msg = f"{application_id}.{expires}".encode()
    return hmac.new(_key(secret), msg, hashlib.sha256).hexdigest()[:32]


def link_key(secret: str, application_id: str, applied_at: datetime) -> str:
    expires = int(applied_at.timestamp()) + LINK_DAYS * 86400
    return f"{expires}.{_sign(secret, application_id, expires)}"


def check_key(
    secret: str, application_id: str, key: str, now: float | None = None
) -> Literal["ok", "expired", "invalid"]:
    try:
        expires_s, sig = key.split(".", 1)
        expires = int(expires_s)
    except ValueError:
        return "invalid"
    if not hmac.compare_digest(sig, _sign(secret, application_id, expires)):
        return "invalid"
    return "ok" if (time.time() if now is None else now) < expires else "expired"
