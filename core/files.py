"""Private file storage (resumes now, call audio later).

`LocalFileStore` keeps files under DATA_DIR/files, which is git-ignored and never served
directly. A Supabase Storage version will have the same two methods.
"""

from pathlib import Path
from uuid import uuid4


class LocalFileStore:
    def __init__(self, root: Path):
        self.root = Path(root) / "files"

    def save(self, category: str, data: bytes, extension: str) -> str:
        if not category.isalnum() or not extension.isalnum():
            raise ValueError("category and extension must be letters or digits only")
        rel = f"{category}/{uuid4().hex}.{extension}"
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return rel

    def read(self, rel: str) -> bytes:
        path = (self.root / rel).resolve()
        if self.root.resolve() not in path.parents:
            raise ValueError("path escapes the file store")
        return path.read_bytes()

    def delete(self, rel: str) -> None:
        path = (self.root / rel).resolve()
        if self.root.resolve() in path.parents:
            path.unlink(missing_ok=True)
