import json

import pytest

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
    cache = ResponseCache(tmp_path)
    payload = {"message": {"items": [{"DOI": "10.1234/example"}]}}
    key = build_cache_key("crossref", "request", {})

    cache.set(key, payload)

    assert cache.get(key) == payload
    cache_file = tmp_path / f"{key}.json"
    assert json.loads(cache_file.read_text(encoding="utf-8")) == payload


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
