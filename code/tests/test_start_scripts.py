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
MOBILE_ACCESS_SCRIPT = CODE_DIR / "scripts" / "mobile-access.ps1"
QR_GENERATOR = CODE_DIR / "scripts" / "generate_qr.py"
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


def run_mobile_access_command(command: str) -> str:
    completed = subprocess.run(
        [
            POWERSHELL,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            f". '{MOBILE_ACCESS_SCRIPT}'; {command}",
        ],
        cwd=CODE_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    output = completed.stdout + completed.stderr
    assert completed.returncode == 0, output
    return completed.stdout.strip()


def test_mobile_access_selects_loopback_by_default_and_lan_only_when_requested():
    if POWERSHELL is None:
        pytest.skip("PowerShell is unavailable")

    payload = json.loads(
        run_mobile_access_command(
            "@{ defaultHost = Get-WenmaiBindHost; "
            "lanHost = Get-WenmaiBindHost -Lan } | ConvertTo-Json -Compress"
        )
    )

    assert payload == {
        "defaultHost": "127.0.0.1",
        "lanHost": "0.0.0.0",
    }
    start_script = (CODE_DIR / "start.ps1").read_text(encoding="utf-8")
    assert "Get-WenmaiBindHost -Lan:$Lan" in start_script
    assert "-ListenHost $listenHost" in start_script
    assert '"--host",' in start_script


def test_mobile_access_extracts_only_an_actual_private_ipv4():
    if POWERSHELL is None:
        pytest.skip("PowerShell is unavailable")

    payload = json.loads(
        run_mobile_access_command(
            "$selected = Select-WenmaiLanIPv4 -Addresses "
            "@('127.0.0.1','169.254.10.2','8.8.8.8',"
            "'192.168.1.49','10.0.0.8'); "
            "@{ selected = $selected; "
            "loopbackPrivate = Test-WenmaiPrivateIPv4 -Address "
            "'127.0.0.1'; url = Get-WenmaiLanUrl "
            "-IPv4 $selected -Port 8000 -Path '/mobile' } "
            "| ConvertTo-Json -Compress"
        )
    )

    assert payload == {
        "selected": "192.168.1.49",
        "loopbackPrivate": False,
        "url": "http://192.168.1.49:8000/mobile",
    }


def test_mobile_access_generates_stable_qr_png_and_reports_missing_dependency(
    tmp_path,
):
    if POWERSHELL is None:
        pytest.skip("PowerShell is unavailable")

    output_path = tmp_path / ".tmp" / "wenmai-mobile-qr.png"
    payload = json.loads(
        run_mobile_access_command(
            "$result = New-WenmaiQrCode "
            "-Uri 'http://192.168.1.49:8000/mobile' "
            f"-OutputPath '{output_path}' "
            f"-GeneratorPath '{QR_GENERATOR}'; "
            "$result | ConvertTo-Json -Compress"
        )
    )

    assert payload["Status"] == "generated"
    assert Path(payload["Path"]) == output_path
    assert output_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

    fake_generator = tmp_path / "missing_qr.py"
    fake_generator.write_text(
        "import sys\n"
        "print('QR_DEPENDENCY_MISSING: install qrcode[pil]', file=sys.stderr)\n"
        "raise SystemExit(2)\n",
        encoding="utf-8",
    )
    fallback = json.loads(
        run_mobile_access_command(
            "$result = New-WenmaiQrCode "
            "-Uri 'http://192.168.1.49:8000/mobile' "
            f"-OutputPath '{tmp_path / 'missing.png'}' "
            f"-GeneratorPath '{fake_generator}'; "
            "$result | ConvertTo-Json -Compress"
        )
    )
    assert fallback["Status"] == "dependency_missing"
    assert fallback["Path"] is None
    assert "qrcode[pil]" in fallback["InstallHint"]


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
