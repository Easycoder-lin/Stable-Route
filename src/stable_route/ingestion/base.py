"""Shared collector interface and HTTP helpers."""

from __future__ import annotations

import asyncio
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import httpx

from stable_route.config import SourceConfig
from stable_route.models.common import CollectionResult, CollectionStatus, utc_now


USER_AGENT = "StableRoute academic MVP contact: university-final-project"


class BaseCollector(ABC):
    """Abstract public-data collector."""

    source_name: str
    display_name: str

    def __init__(self, config: SourceConfig, root: Path, offline: bool = False) -> None:
        self.config = config
        self.root = root
        self.offline = offline

    @abstractmethod
    async def collect(self) -> CollectionResult:
        """Collect raw data from a public source or offline fixture."""

    def fixture_path(self, filename: str) -> Path:
        """Return a test fixture path."""
        return self.root / "tests" / "fixtures" / filename

    def load_fixture(self, filename: str) -> Any:
        """Load a JSON or text fixture."""
        path = self.fixture_path(filename)
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            return json.loads(text)
        return text

    def fixture_result(self, filename: str) -> CollectionResult:
        """Return a fixture-backed collection result without network access."""
        return CollectionResult(
            source=self.source_name,
            status=CollectionStatus.CACHED,
            collected_at=utc_now(),
            request_metadata={"fixture": str(self.fixture_path(filename)), "method": "fixture"},
            raw_payload=self.load_fixture(filename),
            used_cache=True,
            data_freshness="fixture",
        )

    async def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        """Perform an HTTP request with retry, timeout, and rate-limit handling."""
        timeout = self.config.timeout_seconds
        retries = max(self.config.max_retries, 0)
        headers = kwargs.pop("headers", {})
        headers["User-Agent"] = USER_AGENT
        last_error: Exception | None = None
        async with httpx.AsyncClient(timeout=timeout, headers=headers) as client:
            for attempt in range(retries + 1):
                try:
                    response = await client.request(method, url, **kwargs)
                    if response.status_code == 429 and attempt < retries:
                        await asyncio.sleep(2**attempt)
                        continue
                    response.raise_for_status()
                    return response
                except (httpx.HTTPError, httpx.TimeoutException) as exc:
                    last_error = exc
                    if attempt >= retries:
                        break
                    await asyncio.sleep(2**attempt)
        raise RuntimeError(f"{self.source_name} request failed: {last_error}") from last_error

    def build_url(self) -> str:
        """Build source URL from base_url and path."""
        base = (self.config.base_url or "").rstrip("/")
        path = self.config.path or ""
        return f"{base}{path}"
