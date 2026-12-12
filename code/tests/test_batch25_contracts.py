from __future__ import annotations

import importlib.util
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import threading
import time

import pytest
from fastapi.testclient import TestClient

from src.utils.errors import RateLimitError
from web.app import API_VERSION, create_app
from web.jobs import JobManager, PipelineRunner


CODE_DIR = Path(__file__).resolve().parents[1]
ACCEPTANCE_SERVER_PATH = CODE_DIR / "scripts" / "batch23_acceptance_server.py"
SUPPORTED_SOURCES = [
    "crossref",
    "openalex",
    "arxiv",
]


def _load_acceptance_server():
    spec = importlib.util.spec_from_file_location(
        "batch25_acceptance_server",
        ACCEPTANCE_SERVER_PATH,
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("port", [8000, 5173])
def test_acceptance_port_validator_rejects_production_ports(port):
    server = _load_acceptance_server()

    with pytest.raises(
        server.AcceptanceServiceError,
        match="正式服务保留端口",
    ):
        server.validate_acceptance_port(port)


def test_acceptance_main_exits_before_uvicorn_for_production_port(
    monkeypatch,
):
    server = _load_acceptance_server()

    def unexpected_run(*_args, **_kwargs):
        raise AssertionError("uvicorn must not start on a production port")

    monkeypatch.setattr(server.uvicorn, "run", unexpected_run)

    with pytest.raises(SystemExit) as caught:
        server.main(["--port", "8000"])

    assert caught.value.code == 2


def _health_handler(payload: dict[str, object]):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, _format: str, *_args) -> None:
            return

    return Handler


@pytest.mark.parametrize(
    ("runtime", "message"),
    [
        ("production", "非验收服务"),
        ("acceptance", "验收服务已运行"),
    ],
)
def test_acceptance_server_refuses_an_occupied_port(runtime, message):
    server = _load_acceptance_server()
    listener = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        _health_handler(
            {
                "status": "ok",
                "service": "wenmai-api",
                "version": "batch-28",
                "runtime": runtime,
            }
        ),
    )
    thread = threading.Thread(target=listener.serve_forever, daemon=True)
    thread.start()
    try:
        with pytest.raises(server.AcceptanceServiceError, match=message):
            server.ensure_acceptance_port_available(
                "127.0.0.1",
                listener.server_port,
            )
    finally:
        listener.shutdown()
        listener.server_close()
        thread.join(timeout=2)


def test_acceptance_server_accepts_a_free_isolated_port():
    server = _load_acceptance_server()
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()

    server.ensure_acceptance_port_available("127.0.0.1", port)


def test_production_health_is_batch25_and_identifies_runtime(tmp_path):
    manager = JobManager(data_dir=tmp_path / "jobs")
    client = TestClient(
        create_app(
            job_manager=manager,
            static_dir=tmp_path / "static",
        )
    )
    try:
        response = client.get("/api/health")

        assert response.status_code == 200
        assert response.json() == {
            "status": "ok",
            "service": "wenmai-api",
            "version": API_VERSION,
            "runtime": "production",
        }
        assert API_VERSION == "batch-29"
    finally:
        manager.shutdown()


def test_capabilities_lists_the_three_registered_production_fetchers(
    monkeypatch,
    tmp_path,
):
    secret = "batch29-mailto-never-exposed"
    monkeypatch.setenv("OPENALEX_MAILTO", secret)
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(),
    )
    client = TestClient(
        create_app(
            job_manager=manager,
            static_dir=tmp_path / "static",
        )
    )
    try:
        response = client.get("/api/capabilities")

        assert response.status_code == 200
        assert response.json()["sources"] == SUPPORTED_SOURCES
        assert response.json()["openalex_mailto_configured"] is True
        assert "semantic_scholar" not in response.text
        assert secret not in response.text
    finally:
        manager.shutdown()


def test_acceptance_app_can_identify_itself_without_changing_service_name(
    tmp_path,
):
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={
                "crossref": lambda *_args, **_kwargs: [],
                "openalex": lambda *_args, **_kwargs: [],
            }
        ),
    )
    client = TestClient(
        create_app(
            job_manager=manager,
            static_dir=tmp_path / "static",
            api_version="batch-29-acceptance",
            runtime_role="acceptance",
        )
    )
    try:
        payload = client.get("/api/health").json()
        capabilities = client.get("/api/capabilities").json()

        assert payload["service"] == "wenmai-api"
        assert payload["runtime"] == "acceptance"
        assert payload["version"] == "batch-29-acceptance"
        assert capabilities["sources"] == ["crossref", "openalex"]
    finally:
        manager.shutdown()


def test_rate_limited_source_uses_structured_retryable_error(tmp_path):
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={
                "crossref": lambda *_args, **_kwargs: [],
                "openalex": lambda *_args, **_kwargs: (
                    _raise_rate_limit()
                ),
            }
        ),
    )
    client = TestClient(
        create_app(
            job_manager=manager,
            static_dir=tmp_path / "static",
        )
    )
    try:
        created = client.post(
            "/api/search",
            json={
                "topic": "structured rate limit",
                "start_year": 2021,
                "end_year": 2026,
                "sources": ["crossref", "openalex"],
                "limit_per_source": 5,
                "timeout_seconds": 5,
            },
        )
        job_id = created.json()["job_id"]
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            job = client.get(f"/api/jobs/{job_id}").json()
            if job["status"] in {"completed", "partial", "failed"}:
                break
            time.sleep(0.01)
        else:
            raise AssertionError("job did not finish")

        failed = next(
            source
            for source in job["sources"]
            if source["source"] == "openalex"
        )
        assert job["status"] == "partial"
        assert failed["error_code"] == "rate_limited"
        assert failed["retryable"] is True
        assert "限流" in failed["error"]
    finally:
        manager.shutdown()


def _raise_rate_limit():
    raise RateLimitError("OpenAlex rate limit persisted after 1 attempts")
