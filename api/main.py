"""Aria HTTP API. Phase 0 exposes only a health route."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import get_settings

settings = get_settings()

app = FastAPI(title="Aria Screening API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check. Does not touch the database, so it stays fast and free."""
    return {"status": "ok", "service": "aria-api", "version": app.version}
