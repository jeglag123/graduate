from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

import pytest


CODE_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = CODE_DIR.parent
START_SCRIPT = CODE_DIR / "start.ps1"
FRONTEND_DIR = CODE_DIR / "frontend"
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell")


def test_web_only_start_script_no_longer_accepts_lan_mode():
    if POWERSHELL is None:
        pytest.skip("PowerShell is unavailable")

    command = (
        f"$command = Get-Command -Name '{START_SCRIPT}'; "
        "$command.Parameters.Keys | ConvertTo-Json -Compress"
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

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "Lan" not in json.loads(completed.stdout)


def test_web_only_mobile_access_and_qr_artifacts_are_removed():
    removed_paths = [
        CODE_DIR / "scripts" / "mobile-access.ps1",
        CODE_DIR / "scripts" / "generate_qr.py",
        FRONTEND_DIR / "scripts" / "a6-mobile-acceptance.mjs",
        FRONTEND_DIR / "tests" / "a6-contracts.test.mjs",
        FRONTEND_DIR / "src" / "features" / "mobile",
        FRONTEND_DIR / "src" / "hooks" / "useMobileDiagnostics.ts",
        FRONTEND_DIR / "src" / "lib" / "mobileDiagnostics.ts",
    ]

    remaining = [
        str(path.relative_to(ROOT_DIR))
        for path in removed_paths
        if path.exists()
    ]
    assert remaining == []


def test_web_only_python_requirements_do_not_install_qr_generation():
    requirements = (CODE_DIR / "requirements.txt").read_text(
        encoding="utf-8"
    )
    package_names = {
        line.split(";", 1)[0]
        .split("[", 1)[0]
        .split("=", 1)[0]
        .split(">", 1)[0]
        .split("<", 1)[0]
        .strip()
        .casefold()
        for line in requirements.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }

    assert "qrcode" not in package_names


def test_web_only_frontend_manifest_has_no_mobile_acceptance_command():
    package = json.loads(
        (FRONTEND_DIR / "package.json").read_text(encoding="utf-8")
    )

    assert "acceptance:a6" not in package["scripts"]


def test_mobile_access_guide_is_archived_after_feature_removal():
    active = ROOT_DIR / "doc" / "MOBILE_ACCESS.md"
    archived = (
        ROOT_DIR
        / "doc"
        / "archive"
        / "history"
        / "MOBILE_ACCESS_A6.md"
    )

    assert not active.exists()
    assert archived.exists()
