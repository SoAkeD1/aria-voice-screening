"""HR login without a third-party auth service.

- Passwords are stored only as scrypt hashes (salted, slow to brute-force) in HR_USERS.
- A login returns a session token: "<email>.<expiry>.<HMAC>", signed with SESSION_SECRET.
  The API sets it as an HttpOnly cookie, so page scripts cannot read it.
- Every HR route checks the token on the server. Candidates never get one.

Make a hash:  uv run python -m core.hr_auth            (asks for the password, prints the hash)
"""

import base64
import hashlib
import hmac
import secrets
import time

SESSION_HOURS = 12
_N, _R, _P = 2**14, 8, 1


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        kind, salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    if kind != "scrypt":
        return False
    expected = hash_password(password, bytes.fromhex(salt_hex)).split("$")[2]
    return hmac.compare_digest(expected, digest_hex)


def parse_users(raw: str) -> dict[str, str]:
    """HR_USERS = "a@x.com=scrypt$..$..,b@y.com=scrypt$..$.." -> {email: hash}."""
    users = {}
    for item in filter(None, (p.strip() for p in raw.split(","))):
        email, _, hashed = item.partition("=")
        if email and hashed:
            users[email.strip().lower()] = hashed.strip()
    return users


_DUMMY = hash_password("not-a-real-password")


def check_login(users: dict[str, str], email: str, password: str) -> bool:
    stored = users.get(email.strip().lower())
    ok = verify_password(password, stored or _DUMMY)  # same work for unknown emails
    return stored is not None and ok


def _sign(secret: str, body: str) -> str:
    if len(secret) < 32:
        raise ValueError("SESSION_SECRET must be at least 32 characters")
    mac = hmac.new(secret.encode(), body.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac).decode().rstrip("=")


def make_session(secret: str, email: str, now: float | None = None) -> str:
    expires = int((time.time() if now is None else now) + SESSION_HOURS * 3600)
    enc = base64.urlsafe_b64encode(email.encode()).decode().rstrip("=")  # cookie-safe: no "="
    body = f"{enc}.{expires}"
    return f"{body}.{_sign(secret, body)}"


def read_session(secret: str, token: str, now: float | None = None) -> str | None:
    """The HR email if the token is genuine and not expired, else None."""
    try:
        enc_email, expires_s, sig = token.split(".")
        body = f"{enc_email}.{expires_s}"
        if not hmac.compare_digest(sig, _sign(secret, body)):
            return None
        if (time.time() if now is None else now) >= int(expires_s):
            return None
        return base64.urlsafe_b64decode(enc_email + "=" * (-len(enc_email) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return None


if __name__ == "__main__":
    import getpass

    first = getpass.getpass("New HR password: ")
    if len(first) < 10:
        raise SystemExit("Use at least 10 characters.")
    if getpass.getpass("Again: ") != first:
        raise SystemExit("The two passwords differ.")
    print("Add this to HR_USERS in .env as  your@email=<hash>  :")
    print(hash_password(first))
