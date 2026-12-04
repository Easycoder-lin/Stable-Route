"""Raw snapshot storage."""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any
from uuid import uuid4

from stable_route.models.common import CollectionResult, json_ready


SECRET_KEYS = {"apikey", "api_key", "key", "token", "authorization"}


def redact_secrets(value: Any) -> Any:
    """Remove likely secrets from nested request metadata."""
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            if key.lower() in SECRET_KEYS:
                redacted[key] = "[REDACTED]"
            else:
                redacted[key] = redact_secrets(item)
        return redacted
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    return value


class RawStore:
    """Persist unmodified collector responses as timestamped JSON snapshots."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def save(self, result: CollectionResult) -> Path:
        """Save a collection result and return the snapshot path."""
        collected_date = result.collected_at.date().isoformat()
        stamp = result.collected_at.strftime("%Y%m%dT%H%M%S%fZ")
        directory = self.root / result.source / collected_date
        directory.mkdir(parents=True, exist_ok=True)
        payload_for_hash = json.dumps(json_ready(result.raw_payload), sort_keys=True, ensure_ascii=False)
        content_hash = "sha256:" + hashlib.sha256(payload_for_hash.encode("utf-8")).hexdigest()
        document = {
            "source": result.source,
            "collected_at": result.collected_at,
            "status": result.status,
            "schema_version": result.schema_version,
            "request_metadata": redact_secrets(result.request_metadata),
            "content_hash": content_hash,
            "raw_payload": result.raw_payload,
            "error": result.error,
            "used_cache": result.used_cache,
            "data_freshness": result.data_freshness,
        }
        final_path = directory / f"{stamp}_{uuid4().hex}.json"
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=directory, delete=False) as handle:
            json.dump(json_ready(document), handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            temp_path = Path(handle.name)
        temp_path.replace(final_path)
        return final_path

    def latest_for_source(self, source: str) -> Path | None:
        """Return a snapshot with the latest collection timestamp, if available."""
        source_dir = self.root / source
        if not source_dir.exists():
            return None
        candidates = sorted(source_dir.glob("*/*.json"))
        return candidates[-1] if candidates else None
