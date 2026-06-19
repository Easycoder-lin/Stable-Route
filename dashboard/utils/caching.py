"""Small file-cache helpers used outside Streamlit tests."""

from __future__ import annotations

from pathlib import Path


def file_cache_key(path: Path) -> tuple[str, float | None]:
    """Return a cache key that changes when a file modification time changes."""
    return (str(path), path.stat().st_mtime if path.exists() else None)
