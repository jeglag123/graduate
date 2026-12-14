from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import threading

import pytest


CODE_DIR = Path(__file__).resolve().parents[1]
HEALTH_SCRIPT = CODE_DIR / "scripts" / "health.ps1"
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell")


class HealthHandler(BaseHTTPRequestHandler):
    service = "wenmai-api"
    version = "test"
    runtime = "production"
    include_runtime = True

    def do_GET(self) -> None:
        health = {
            "status": "ok",
            "service": self.service,
            "version": self.version,
        }
        if self.include_runtime:
            health["runtime"] = self.runtime
        payload = json.dumps(health).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, _format: str, *_args) -> None:
        return


class PlainHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(404)
        self.end_headers()

    def log_message(self, _format: str, *_args) -> None:
        return


@pytest.mark.parametrize(
    ("service", "expected"),
    [
        ("wenmai-api", True),
        ("another-ok-service", False),
    ],
)
def test_start_health_requires_wenmai_service(service, expected):
    if POWERSHELL is None:
        pytest.skip("PowerShell is unavailable")

    handler = type(
        "ConfiguredHealthHandler",
        (HealthHandler,),
        {"service": service},
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        command = (
            f". '{HEALTH_SCRIPT}'; "
            f"if (Test-WenmaiBackendHealth -Port {server.server_port}) "
            "{ exit 0 } else { exit 1 }"
        )
        completed = subprocess.run(
            [POWERSHELL, "-NoProfile", "-Command", command],
            cwd=CODE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert (completed.returncode == 0) is expected, (
        completed.stdout + completed.stderr
    )


@pytest.mark.parametrize(
    ("version", "runtime", "expected"),
    [
        ("batch-32", "production", True),
        ("batch-25", "production", False),
        ("batch-32", "acceptance", False),
    ],
)
def test_start_health_requires_version_and_production_runtime(
    version,
    runtime,
    expected,
):
    if POWERSHELL is None:
        pytest.skip("PowerShell is unavailable")

    handler = type(
        "VersionedHealthHandler",
        (HealthHandler,),
        {
            "version": version,
            "runtime": runtime,
        },
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        command = (
            f". '{HEALTH_SCRIPT}'; "
            "if (Test-WenmaiBackendHealth "
            f"-Port {server.server_port} -ExpectedVersion 'batch-32') "
            "{ exit 0 } else { exit 1 }"
        )
        completed = subprocess.run(
            [POWERSHELL, "-NoProfile", "-Command", command],
            cwd=CODE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert (completed.returncode == 0) is expected, (
        completed.stdout + completed.stderr
    )


def test_start_health_rejects_a_service_without_runtime_identity():
    if POWERSHELL is None:
        pytest.skip("PowerShell is unavailable")

    handler = type(
        "MissingRuntimeHealthHandler",
        (HealthHandler,),
        {
            "version": "batch-32",
            "include_runtime": False,
        },
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        command = (
            f". '{HEALTH_SCRIPT}'; "
            "if (Test-WenmaiBackendHealth "
            f"-Port {server.server_port} -ExpectedVersion 'batch-32') "
            "{ exit 0 } else { exit 1 }"
        )
        completed = subprocess.run(
            [POWERSHELL, "-NoProfile", "-Command", command],
            cwd=CODE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert completed.returncode != 0, (
        completed.stdout + completed.stderr
    )


@pytest.mark.parametrize(
    ("version", "runtime", "include_runtime", "expected"),
    [
        ("batch-32", "production", True, True),
        ("batch-29", "production", True, False),
        ("batch-32", "acceptance", True, False),
        ("batch-32", "production", False, False),
    ],
)
def test_start_backend_reuses_only_the_current_production_identity(
    version,
    runtime,
    include_runtime,
    expected,
):
    if POWERSHELL is None:
        pytest.skip("PowerShell is unavailable")

    handler = type(
        "StartBackendHealthHandler",
        (HealthHandler,),
        {
            "version": version,
            "runtime": runtime,
            "include_runtime": include_runtime,
        },
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        completed = subprocess.run(
            [
                POWERSHELL,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(CODE_DIR / "start-backend.ps1"),
                "-Port",
                str(server.server_port),
            ],
            cwd=CODE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    output = completed.stdout + completed.stderr
    if expected:
        assert completed.returncode == 0, output
        assert "无需重复启动" in output
    else:
        assert completed.returncode != 0, output
        assert "已有 wenmai-api" in output


def test_start_backend_port_conflict_still_rejects_a_non_wenmai_service():
    if POWERSHELL is None:
        pytest.skip("PowerShell is unavailable")

    server = ThreadingHTTPServer(("127.0.0.1", 0), PlainHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        completed = subprocess.run(
            [
                POWERSHELL,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(CODE_DIR / "start-backend.ps1"),
                "-Port",
                str(server.server_port),
            ],
            cwd=CODE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    output = completed.stdout + completed.stderr
    assert completed.returncode != 0, output
    assert "占用" in output or "已被" in output
