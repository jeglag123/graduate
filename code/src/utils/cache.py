"""JSON response cache shared by academic API adapters."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.utils.errors import SerializationError, ValidationError


_DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "cache"
_CACHE_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_CACHE_LOCK = threading.RLock()
_KEY_LOCKS: dict[str, threading.RLock] = {}
CACHE_SCHEMA = "academic-api-response"
CACHE_VERSION = 2
DEFAULT_CACHE_TTL_SECONDS = 6 * 60 * 60
DEFAULT_EMPTY_CACHE_TTL_SECONDS = 15 * 60


@dataclass(frozen=True)
class CacheEntry:
    """A validated cache entry with provenance and expiration metadata."""

    schema: str
    version: int
    fetched_at: str
    expires_at: float
    ttl_seconds: float
    payload: Any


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
    """Store versioned JSON payloads on disk with finite TTLs."""

    def __init__(
        self,
        directory: str | Path | None = None,
        *,
        ttl_seconds: float = DEFAULT_CACHE_TTL_SECONDS,
        empty_ttl_seconds: float = DEFAULT_EMPTY_CACHE_TTL_SECONDS,
        schema: str = CACHE_SCHEMA,
        version: int = CACHE_VERSION,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.directory = _DEFAULT_CACHE_DIR if directory is None else Path(directory)
        self.ttl_seconds = _validate_ttl(ttl_seconds, "ttl_seconds")
        self.empty_ttl_seconds = _validate_ttl(
            empty_ttl_seconds,
            "empty_ttl_seconds",
        )
        if not isinstance(schema, str) or not schema.strip():
            raise ValidationError("schema must be a non-empty string")
        if (
            not isinstance(version, int)
            or isinstance(version, bool)
            or version <= 0
        ):
            raise ValidationError("version must be a positive integer")
        if not callable(clock):
            raise ValidationError("clock must be callable")
        self.schema = schema.strip()
        self.version = version
        self._clock = clock

    def get(self, key: str) -> Any | None:
        """Return a cached payload, or None when the key is absent."""
        entry = self.get_entry(key)
        return None if entry is None else entry.payload

    def get_entry(self, key: str) -> CacheEntry | None:
        """Return validated metadata and payload, deleting stale entries."""
        path = self._path_for(key)
        file_token: tuple[int, int, int, int] | None = None
        try:
            with path.open("r", encoding="utf-8") as cache_file:
                file_token = _file_token(os.fstat(cache_file.fileno()))
                stored = json.load(cache_file)
        except FileNotFoundError:
            return None
        except (json.JSONDecodeError, UnicodeError):
            _delete_if_unchanged(path, file_token)
            return None

        entry = self._entry_from_stored(stored)
        if (
            entry is None
            or entry.schema != self.schema
            or entry.version != self.version
            or self._clock() >= entry.expires_at
        ):
            _delete_if_unchanged(path, file_token)
            return None
        return entry

    def set(
        self,
        key: str,
        payload: Any,
        *,
        ttl_seconds: float | None = None,
    ) -> None:
        """Write a JSON payload for the key, replacing any previous value."""
        path = self._path_for(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        ttl = (
            self.ttl_seconds
            if ttl_seconds is None
            else _validate_ttl(ttl_seconds, "ttl_seconds")
        )
        now = float(self._clock())
        if not math.isfinite(now):
            raise ValidationError("clock must return a finite number")
        fetched_at = (
            datetime.fromtimestamp(now, tz=timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        )
        stored = {
            "schema": self.schema,
            "version": self.version,
            "fetched_at": fetched_at,
            "expires_at": now + ttl,
            "ttl_seconds": ttl,
            "payload": payload,
        }
        try:
            serialized = json.dumps(
                stored,
                ensure_ascii=False,
                indent=2,
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise SerializationError(
                "cache payload is not JSON serializable"
            ) from exc

        with self._lock_for(path):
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
                with _CACHE_LOCK:
                    os.replace(temporary_path, path)
            except BaseException:
                temporary_path.unlink(missing_ok=True)
                raise

    def delete(self, key: str) -> None:
        """Remove a cached payload; a missing key is not an error."""
        path = self._path_for(key)
        with self._lock_for(path):
            path.unlink(missing_ok=True)

    def delete_if_payload(self, key: str, payload: Any) -> None:
        """Delete only when the current cache payload still equals ``payload``."""
        path = self._path_for(key)
        with self._lock_for(path):
            entry = self.get_entry(key)
            if entry is not None and entry.payload == payload:
                path.unlink(missing_ok=True)

    def get_or_fetch(
        self,
        key: str,
        fetch: Callable[[], Any],
        *,
        force_refresh: bool = False,
        ttl_seconds: float | None = None,
        empty_ttl_seconds: float | None = None,
        is_empty: Callable[[Any], bool] | None = None,
    ) -> Any:
        """Return a fresh cache hit, or fetch and cache one successful payload."""
        if not isinstance(force_refresh, bool):
            raise ValidationError("force_refresh must be a boolean")
        if is_empty is not None and not callable(is_empty):
            raise ValidationError("is_empty must be callable or None")
        path = self._path_for(key)
        with self._lock_for(path):
            if not force_refresh:
                cached = self.get(key)
                if cached is not None:
                    return cached

            payload = fetch()
            effective_ttl = (
                self.ttl_seconds
                if ttl_seconds is None
                else _validate_ttl(ttl_seconds, "ttl_seconds")
            )
            if is_empty is not None and is_empty(payload):
                effective_ttl = (
                    self.empty_ttl_seconds
                    if empty_ttl_seconds is None
                    else _validate_ttl(
                        empty_ttl_seconds,
                        "empty_ttl_seconds",
                    )
                )
            self.set(key, payload, ttl_seconds=effective_ttl)
            return payload

    def _entry_from_stored(self, stored: Any) -> CacheEntry | None:
        if not isinstance(stored, dict):
            return None
        if any(
            key not in stored
            for key in (
                "schema",
                "version",
                "fetched_at",
                "expires_at",
                "ttl_seconds",
                "payload",
            )
        ):
            return None

        schema = stored["schema"]
        version = stored["version"]
        fetched_at = stored["fetched_at"]
        expires_at = stored["expires_at"]
        ttl_seconds = stored["ttl_seconds"]
        if not isinstance(schema, str) or not schema.strip():
            return None
        if (
            not isinstance(version, int)
            or isinstance(version, bool)
            or version <= 0
        ):
            return None
        if not isinstance(fetched_at, str) or not fetched_at.endswith("Z"):
            return None
        if (
            isinstance(expires_at, bool)
            or not isinstance(expires_at, (int, float))
            or not math.isfinite(float(expires_at))
        ):
            return None
        if (
            isinstance(ttl_seconds, bool)
            or not isinstance(ttl_seconds, (int, float))
            or not math.isfinite(float(ttl_seconds))
            or ttl_seconds <= 0
        ):
            return None
        return CacheEntry(
            schema=schema,
            version=version,
            fetched_at=fetched_at,
            expires_at=float(expires_at),
            ttl_seconds=float(ttl_seconds),
            payload=stored["payload"],
        )

    def _path_for(self, key: str) -> Path:
        if not _CACHE_KEY_PATTERN.fullmatch(key):
            raise ValidationError("cache key must contain only safe filename characters")
        return self.directory / f"{key}.json"

    def _lock_for(self, path: Path) -> threading.RLock:
        lock_key = str(path.resolve())
        with _CACHE_LOCK:
            return _KEY_LOCKS.setdefault(
                lock_key,
                threading.RLock(),
            )


def _validate_ttl(value: Any, name: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or value <= 0
    ):
        raise ValidationError(f"{name} must be a positive finite number")
    return float(value)


def _file_token(stat_result: os.stat_result) -> tuple[int, int, int, int]:
    return (
        stat_result.st_dev,
        stat_result.st_ino,
        stat_result.st_size,
        stat_result.st_mtime_ns,
    )


def _delete_if_unchanged(
    path: Path,
    expected_token: tuple[int, int, int, int] | None,
) -> None:
    if expected_token is None:
        return
    with _CACHE_LOCK:
        try:
            current_token = _file_token(path.stat())
        except FileNotFoundError:
            return
        if current_token == expected_token:
            path.unlink(missing_ok=True)
