"""`core/` must stay independent of the voice framework and the web framework.

This lets us test the whole interview brain in text, for free, with no servers.
"""

import ast
from pathlib import Path

CORE_DIR = Path(__file__).resolve().parent.parent
FORBIDDEN = ("livekit", "fastapi", "starlette", "uvicorn")


def imported_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def test_core_does_not_import_livekit_or_fastapi():
    offenders = []
    for path in CORE_DIR.rglob("*.py"):
        bad = imported_roots(path) & set(FORBIDDEN)
        if bad:
            offenders.append(f"{path.relative_to(CORE_DIR)} imports {sorted(bad)}")
    assert not offenders, "core/ must not import these: " + "; ".join(offenders)


def test_the_check_itself_catches_a_forbidden_import(tmp_path):
    sample = tmp_path / "bad.py"
    sample.write_text("from livekit import agents\nimport fastapi.routing\n", encoding="utf-8")
    assert {"livekit", "fastapi"} <= imported_roots(sample)
