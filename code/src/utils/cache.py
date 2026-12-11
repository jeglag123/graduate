"""JSON response cache shared by academic API adapters."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from src.utils.errors import SerializationError, ValidationError


_DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "cache"
_CACHE_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


def build_cache_key(*parts: Any) -> str:
    """Build a stable, filesystem-safe cache key from request identity parts."""
    serialized = json.dumps(
        parts,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


class ResponseCache:
    """Store JSON payloads on disk so successful API calls can be replayed."""

    def __init__(self, directory: str | Path | None = None) -> None:
        self.directory = _DEFAULT_CACHE_DIR if directory is None else Path(directory)

    def get(self, key: str) -> Any | None:
        """Return a cached payload, or None when the key is absent."""
        path = self._path_for(key)
        try:
            with path.open("r", encoding="utf-8") as cache_file:
                return json.load(cache_file)
        except FileNotFoundError:
            return None
        except json.JSONDecodeError as exc:
            raise SerializationError(
                f"cached response for {key} is not valid JSON"
            ) from exc

    def set(self, key: str, payload: Any) -> None:
        """Write a JSON payload for the key, replacing any previous value."""
        path = self._path_for(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("w", encoding="utf-8") as cache_file:
                json.dump(payload, cache_file, ensure_ascii=False, indent=2)
        except (TypeError, ValueError) as exc:
            raise SerializationError(
                "cache payload is not JSON serializable"
            ) from exc

    def get_or_fetch(self, key: str, fetch: Callable[[], Any]) -> Any:
        """Return a cache hit, or fetch once and cache only a success."""
        cached = self.get(key)
        if cached is not None:
            return cached

        payload = fetch()
        self.set(key, payload)
        return payload

    def _path_for(self, key: str) -> Path:
        if not _CACHE_KEY_PATTERN.fullmatch(key):
            raise ValidationError("cache key must contain only safe filename characters")
        return self.directory / f"{key}.json"
