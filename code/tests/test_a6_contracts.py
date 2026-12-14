from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from web.app import create_app
from web.jobs import JobManager, PipelineRunner


def build_client(
    tmp_path: Path,
    *,
    sources: tuple[str, ...] = ("crossref", "openalex", "arxiv"),
) -> tuple[TestClient, JobManager]:
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "index.html").write_text(
        "<html><body><div id=\"root\">文脉 Research Atlas</div></body></html>",
        encoding="utf-8",
    )
    fetchers = {
        source: (lambda *_args, **_kwargs: [])
        for source in sources
    }
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(fetchers=fetchers),
    )
    app = create_app(
        job_manager=manager,
        static_dir=static_dir,
    )
    return TestClient(app), manager


def test_mobile_route_is_a_real_spa_deep_link(tmp_path):
    client, manager = build_client(tmp_path)
    response = client.get("/mobile")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'id="root"' in response.text
    assert "文脉 Research Atlas" in response.text
    manager.shutdown()


def test_capabilities_expose_safe_three_source_booleans(tmp_path):
    client, manager = build_client(
        tmp_path,
        sources=("crossref", "openalex"),
    )
    response = client.get("/api/capabilities")

    assert response.status_code == 200
    assert response.json()["sources"] == ["crossref", "openalex"]
    assert response.json()["source_capabilities"] == {
        "crossref": True,
        "openalex": True,
        "arxiv": False,
    }
    assert "semantic_scholar" not in response.text
    manager.shutdown()


def test_health_capabilities_and_mobile_page_do_not_leak_environment_values(
    tmp_path,
    monkeypatch,
):
    secret = "private-contact@example.test"
    api_key = "sk-a6-must-never-appear"
    monkeypatch.setenv("OPENALEX_MAILTO", secret)
    monkeypatch.setenv("S2_API_KEY", api_key)
    client, manager = build_client(tmp_path)

    health = client.get("/api/health")
    capabilities = client.get("/api/capabilities")
    mobile = client.get("/mobile")

    assert health.status_code == 200
    assert set(health.json()) == {
        "status",
        "service",
        "version",
        "runtime",
    }
    assert capabilities.status_code == 200
    assert capabilities.json()["openalex_mailto_configured"] is True
    combined = health.text + capabilities.text + mobile.text
    assert secret not in combined
    assert api_key not in combined
    assert "OPENALEX_MAILTO=" not in combined
    manager.shutdown()
