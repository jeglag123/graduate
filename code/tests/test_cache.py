import json
from threading import Barrier, BrokenBarrierError, Event, Thread

import pytest

from src.utils import cache as cache_module
from src.utils.cache import ResponseCache, build_cache_key
from src.utils.errors import SerializationError


def test_build_cache_key_is_stable_and_ignores_dict_order():
    first = build_cache_key(
        "crossref",
        "https://api.crossref.org/works",
        {"query": "testing", "rows": 5},
    )
    second = build_cache_key(
        "crossref",
        "https://api.crossref.org/works",
        {"rows": 5, "query": "testing"},
    )

    assert first == second
    assert len(first) == 64


def test_cache_round_trips_a_json_payload(tmp_path):
    cache = ResponseCache(
        tmp_path,
        ttl_seconds=60,
        empty_ttl_seconds=10,
        clock=lambda: 1000.0,
    )
    payload = {"message": {"items": [{"DOI": "10.1234/example"}]}}
    key = build_cache_key("crossref", "request", {})

    cache.set(key, payload)

    assert cache.get(key) == payload
    entry = cache.get_entry(key)
    assert entry is not None
    assert entry.payload == payload
    assert entry.schema == cache.schema
    assert entry.version == cache.version
    assert entry.fetched_at.endswith("Z")
    assert entry.expires_at == 1060.0
    cache_file = tmp_path / f"{key}.json"
    stored = json.loads(cache_file.read_text(encoding="utf-8"))
    assert stored["payload"] == payload
    assert stored["schema"] == cache.schema
    assert stored["version"] == cache.version
    assert stored["fetched_at"].endswith("Z")


def test_get_or_fetch_uses_cache_before_fetching(tmp_path):
    cache = ResponseCache(tmp_path)
    key = build_cache_key("crossref", "request", {})
    cache.set(key, {"message": {"items": []}})

    def should_not_fetch():
        raise AssertionError("fetch must not run for a cache hit")

    assert cache.get_or_fetch(key, should_not_fetch) == {"message": {"items": []}}


def test_get_or_fetch_caches_only_successful_fetches(tmp_path):
    cache = ResponseCache(tmp_path)
    key = build_cache_key("crossref", "request", {})

    def failing_fetch():
        raise RuntimeError("network unavailable")

    with pytest.raises(RuntimeError, match="network unavailable"):
        cache.get_or_fetch(key, failing_fetch)

    assert cache.get(key) is None
    assert list(tmp_path.iterdir()) == []


def test_cache_rejects_payloads_that_cannot_be_serialized(tmp_path):
    cache = ResponseCache(tmp_path)
    key = build_cache_key("crossref", "request", {})

    with pytest.raises(SerializationError, match="cache payload is not JSON serializable"):
        cache.set(key, {"value": {"not": set()}})


def test_set_keeps_previous_payload_readable_until_atomic_replace(
    tmp_path, monkeypatch
):
    cache = ResponseCache(tmp_path)
    key = build_cache_key("crossref", "request", {})
    original = {"message": {"items": []}}
    cache.set(key, original)

    def fail_replace(source, destination):
        # A concurrent reader must still see the complete old payload
        # before the operating-system atomic rename happens.
        assert cache.get(key) == original
        raise OSError("replace failed")

    monkeypatch.setattr(cache_module.os, "replace", fail_replace)

    with pytest.raises(OSError, match="replace failed"):
        cache.set(key, {"message": {"items": [{"DOI": "10.1/new"}]}})

    assert cache.get(key) == original
    assert [path.name for path in tmp_path.iterdir()] == [f"{key}.json"]


def test_get_removes_corrupt_cache_and_allows_refetch(tmp_path):
    cache = ResponseCache(tmp_path)
    key = build_cache_key("crossref", "request", {})
    cache_file = tmp_path / f"{key}.json"
    cache_file.write_text('{"message": ', encoding="utf-8")

    assert cache.get(key) is None
    assert not cache_file.exists()

    fetched = cache.get_or_fetch(key, lambda: {"message": {"items": []}})

    assert fetched == {"message": {"items": []}}
    assert cache.get(key) == {"message": {"items": []}}


def test_expired_cache_is_not_returned_and_is_removed(tmp_path):
    now = [1000.0]
    cache = ResponseCache(
        tmp_path,
        ttl_seconds=30,
        clock=lambda: now[0],
    )
    key = build_cache_key("crossref", "request", {})
    payload = {"message": {"items": [{"DOI": "10.1234/stale"}]}}
    cache.set(key, payload)
    cache_file = tmp_path / f"{key}.json"

    now[0] = 1029.999
    assert cache.get(key) == payload

    now[0] = 1030.0
    assert cache.get(key) is None
    assert not cache_file.exists()


def test_schema_or_version_mismatch_invalidates_cache(tmp_path):
    current = ResponseCache(tmp_path, schema="academic-response", version=3)
    key = build_cache_key("crossref", "request", {})
    current.set(key, {"message": {"items": []}})

    changed_schema = ResponseCache(
        tmp_path,
        schema="academic-response-v2",
        version=3,
    )
    assert changed_schema.get(key) is None

    current.set(key, {"message": {"items": []}})
    changed_version = ResponseCache(
        tmp_path,
        schema="academic-response",
        version=4,
    )
    assert changed_version.get(key) is None


def test_legacy_unversioned_cache_is_invalidated(tmp_path):
    cache = ResponseCache(tmp_path)
    key = build_cache_key("crossref", "request", {})
    cache_file = tmp_path / f"{key}.json"
    cache_file.write_text(
        json.dumps({"message": {"items": []}}),
        encoding="utf-8",
    )

    assert cache.get(key) is None
    assert not cache_file.exists()


def test_get_or_fetch_force_refresh_replaces_a_valid_cache_entry(tmp_path):
    cache = ResponseCache(tmp_path)
    key = build_cache_key("crossref", "request", {})
    cache.set(key, {"message": {"items": [{"DOI": "10.1234/old"}]}})
    fresh = {"message": {"items": [{"DOI": "10.1234/new"}]}}

    fetched = cache.get_or_fetch(
        key,
        lambda: fresh,
        force_refresh=True,
    )

    assert fetched == fresh
    assert cache.get(key) == fresh


def test_get_or_fetch_single_flights_the_same_key_across_cache_instances(
    tmp_path,
):
    first_cache = ResponseCache(tmp_path)
    second_cache = ResponseCache(tmp_path)
    key = build_cache_key("crossref", "single-flight", {})
    start_barrier = Barrier(2)
    fetch_barrier = Barrier(2)
    call_count = [0]
    results = []

    def fetch():
        call_count[0] += 1
        try:
            fetch_barrier.wait(timeout=1)
        except BrokenBarrierError:
            pass
        return {"value": "shared"}

    def worker(cache):
        start_barrier.wait(timeout=2)
        results.append(cache.get_or_fetch(key, fetch))

    threads = [
        Thread(target=worker, args=(first_cache,)),
        Thread(target=worker, args=(second_cache,)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=3)

    assert all(not thread.is_alive() for thread in threads)
    assert call_count == [1]
    assert sorted(result["value"] for result in results) == [
        "shared",
        "shared",
    ]


def test_delete_if_payload_does_not_remove_a_newer_valid_entry(tmp_path):
    cache = ResponseCache(tmp_path)
    key = build_cache_key("semantic_scholar", "generation", {})
    newer = {"total": 0, "offset": 0, "next": None, "data": []}
    stale = {"total": 0, "offset": 0, "next": None, "data": ["stale"]}
    cache.set(key, newer)

    cache.delete_if_payload(key, stale)

    assert cache.get(key) == newer


def test_empty_payloads_use_the_short_ttl(tmp_path):
    now = [1000.0]
    cache = ResponseCache(
        tmp_path,
        ttl_seconds=60,
        empty_ttl_seconds=5,
        clock=lambda: now[0],
    )
    key = build_cache_key("crossref", "request", {})

    cache.get_or_fetch(
        key,
        lambda: {"message": {"items": []}},
        is_empty=lambda payload: not payload["message"]["items"],
    )
    entry = cache.get_entry(key)
    assert entry is not None
    assert entry.expires_at == 1005.0

    now[0] = 1005.0
    assert cache.get(key) is None


def test_invalid_utf8_cache_is_removed_and_treated_as_a_miss(tmp_path):
    cache = ResponseCache(tmp_path)
    key = build_cache_key("crossref", "request", {})
    cache_file = tmp_path / f"{key}.json"
    cache_file.write_bytes(b"\xff\xfe\x00")

    assert cache.get(key) is None
    assert not cache_file.exists()


def test_expired_reader_does_not_delete_a_newer_concurrent_entry(
    tmp_path,
    monkeypatch,
):
    key = build_cache_key("crossref", "request", {})
    old = {"message": {"items": [{"DOI": "10.1234/old"}]}}
    new = {"message": {"items": [{"DOI": "10.1234/new"}]}}
    initial = ResponseCache(
        tmp_path,
        ttl_seconds=10,
        clock=lambda: 1000.0,
    )
    initial.set(key, old)

    loaded = Event()
    release = Event()
    reader = ResponseCache(tmp_path, clock=lambda: 2000.0)
    original_entry_from_stored = reader._entry_from_stored

    def delayed_entry_from_stored(stored):
        loaded.set()
        assert release.wait(timeout=2)
        return original_entry_from_stored(stored)

    monkeypatch.setattr(
        reader,
        "_entry_from_stored",
        delayed_entry_from_stored,
    )
    results = []
    reader_thread = Thread(target=lambda: results.append(reader.get(key)))
    reader_thread.start()
    assert loaded.wait(timeout=2)

    writer = ResponseCache(tmp_path, clock=lambda: 2000.0)
    writer.set(key, new)

    release.set()
    reader_thread.join(timeout=2)

    assert results == [None]
    assert not reader_thread.is_alive()
    assert writer.get(key) == new
