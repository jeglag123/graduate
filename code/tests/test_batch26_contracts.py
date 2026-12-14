from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from web.app import API_VERSION, create_app
from web.jobs import JobManager


CODE_DIR = Path(__file__).resolve().parents[1]


def test_fastapi_serves_production_spa_root_deep_link_and_assets(tmp_path):
    static_dir = tmp_path / "dist"
    assets_dir = static_dir / "assets"
    assets_dir.mkdir(parents=True)
    (static_dir / "index.html").write_text(
        '<div id="root">Research Atlas</div>'
        '<script type="module" src="/assets/app.js"></script>',
        encoding="utf-8",
    )
    (assets_dir / "app.js").write_text(
        "console.log('Research Atlas');",
        encoding="utf-8",
    )
    manager = JobManager(data_dir=tmp_path / "jobs")
    client = TestClient(
        create_app(job_manager=manager, static_dir=static_dir)
    )
    try:
        root = client.get("/")
        deep_link = client.get("/workspace/results/job-26?view=citations")
        asset = client.get("/assets/app.js")

        assert root.status_code == 200
        assert "Research Atlas" in root.text
        assert deep_link.status_code == 200
        assert "Research Atlas" in deep_link.text
        assert asset.status_code == 200
        assert "javascript" in asset.headers["content-type"]
        assert client.get("/api/not-a-real-route").status_code == 404
    finally:
        manager.shutdown()


def test_production_health_is_batch32():
    assert API_VERSION == "batch-32"


def test_start_script_defaults_to_one_port_and_keeps_vite_for_dev_only():
    script = (CODE_DIR / "start.ps1").read_text(encoding="utf-8")

    assert "[switch]$Dev" in script
    assert "$needsNpm = $Dev -or $Build" in script
    assert '"--host",' in script
    assert '"127.0.0.1",' in script
    assert "http://127.0.0.1:8000" in script
    assert "开发模式（非最终入口）" in script
    assert "最终入口：http://127.0.0.1:8000" in script
    assert "LastWriteTime" in script
    assert "Test-WenmaiBackendHealth" in script


def test_frontend_version_is_batch27():
    package = (CODE_DIR / "frontend" / "package.json").read_text(
        encoding="utf-8"
    )

    assert '"version": "0.32.0"' in package
