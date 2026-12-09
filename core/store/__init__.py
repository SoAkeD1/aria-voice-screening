"""Data store. Use `get_store()`; never read data files or SQL directly."""

from core.config import get_settings
from core.store.base import AlreadyExists, NotFound, Store
from core.store.json_store import JsonStore

__all__ = ["AlreadyExists", "JsonStore", "NotFound", "Store", "get_store"]


def get_store() -> Store:
    settings = get_settings()
    if settings.data_backend == "json":
        return JsonStore(settings.data_dir)
    raise NotImplementedError(
        "DATA_BACKEND=supabase is not built yet; set DATA_BACKEND=json in .env for now"
    )
