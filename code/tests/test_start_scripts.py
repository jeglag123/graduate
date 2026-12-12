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

    def do_GET(self) -> None:
        payload = json.dumps(
            {
                "status": "ok",
                "service": self.service,
                "version": self.version,
                "runtime": self.runtime,
            }
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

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
        ("batch-25", "production", True),
        ("batch-24", "production", False),
        ("batch-25", "acceptance", False),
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
            f"-Port {server.server_port} -ExpectedVersion 'batch-25') "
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
