"""JSON response cache shared by academic API adapters."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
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
            path.unlink(missing_ok=True)
            return None

    def set(self, key: str, payload: Any) -> None:
        """Write a JSON payload for the key, replacing any previous value."""
        path = self._path_for(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            serialized = json.dumps(
                payload,
                ensure_ascii=False,
                indent=2,
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise SerializationError(
                "cache payload is not JSON serializable"
            ) from exc

        descriptor, temporary_name = tempfile.mkstemp(
            dir=path.parent,
            prefix=f".{key}.",
            suffix=".tmp",
        )
        temporary_path = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "wb") as temporary_file:
                temporary_file.write(serialized)
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            os.replace(temporary_path, path)
        except BaseException:
            temporary_path.unlink(missing_ok=True)
            raise

    def delete(self, key: str) -> None:
        """Remove a cached payload; a missing key is not an error."""
        self._path_for(key).unlink(missing_ok=True)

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
