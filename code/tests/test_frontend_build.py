from __future__ import annotations

import json
from pathlib import Path

import pytest


CODE_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIR = CODE_DIR / "frontend"
ROOT_DIR = CODE_DIR.parent


def test_frontend_project_has_required_entry_files():
    required_paths = [
        FRONTEND_DIR / "package.json",
        FRONTEND_DIR / "package-lock.json",
        FRONTEND_DIR / "vite.config.ts",
        FRONTEND_DIR / "tsconfig.json",
        FRONTEND_DIR / "index.html",
        FRONTEND_DIR / "src" / "main.tsx",
        FRONTEND_DIR / "src" / "App.tsx",
        FRONTEND_DIR / "src" / "styles" / "index.css",
        FRONTEND_DIR / "src" / "api" / "client.ts",
        FRONTEND_DIR / "src" / "features" / "search" / "SearchForm.tsx",
        FRONTEND_DIR / "src" / "features" / "jobs" / "JobProgress.tsx",
        FRONTEND_DIR / "src" / "features" / "overview" / "ResultsOverview.tsx",
        FRONTEND_DIR / "src" / "charts" / "ChartFrame.tsx",
        FRONTEND_DIR / "src" / "charts" / "TrendAreaChart.tsx",
        FRONTEND_DIR / "src" / "charts" / "SourceHealthBarChart.tsx",
        FRONTEND_DIR / "src" / "features" / "trends" / "TrendsView.tsx",
        FRONTEND_DIR / "src" / "features" / "keywords" / "KeywordsView.tsx",
        FRONTEND_DIR / "src" / "features" / "citations" / "CitationsView.tsx",
        FRONTEND_DIR / "src" / "features" / "topics" / "TopicsView.tsx",
        FRONTEND_DIR / "src" / "features" / "papers" / "PapersView.tsx",
        FRONTEND_DIR / "src" / "features" / "papers" / "PaperDetailDrawer.tsx",
        FRONTEND_DIR / "src" / "features" / "results" / "ResultsWorkspace.tsx",
        FRONTEND_DIR / "src" / "lib" / "analysis.ts",
            FRONTEND_DIR / "src" / "lib" / "paperMetadata.ts",
            FRONTEND_DIR / "src" / "lib" / "paperCollection.ts",
        CODE_DIR / "start.ps1",
        CODE_DIR / "start-backend.ps1",
        ROOT_DIR / "DESIGN.md",
    ]

    missing = [str(path.relative_to(ROOT_DIR)) for path in required_paths if not path.exists()]
    assert not missing, "Missing Batch 18 frontend files: " + ", ".join(missing)


def test_frontend_package_declares_the_batch_18_toolchain():
    package = json.loads((FRONTEND_DIR / "package.json").read_text(encoding="utf-8"))
    dependencies = package["dependencies"]
    dev_dependencies = package["devDependencies"]
    scripts = package["scripts"]

    assert "react" in dependencies
    assert "react-dom" in dependencies
    assert "lucide-react" in dependencies
    assert "recharts" in dependencies
    assert "vite" in dev_dependencies
    assert "typescript" in dev_dependencies
    assert "tailwindcss" in dev_dependencies
    assert "@tailwindcss/vite" in dev_dependencies
    assert scripts["typecheck"] == "tsc --noEmit"
    assert scripts["test"] == "node --test tests/*.test.mjs"
    assert "vite build" in scripts["build"]


def test_vite_build_targets_fastapi_static_dist_and_proxies_api():
    config = (FRONTEND_DIR / "vite.config.ts").read_text(encoding="utf-8")

    assert "../web/static/dist" in config
    assert "127.0.0.1:8000" in config
    assert "/api" in config
    assert "/docs" in config
    assert "/openapi.json" in config
    assert "tailwindcss" in config


def test_frontend_source_is_split_into_focused_features():
    required_sources = [
        "src/components/layout/AppShell.tsx",
        "src/features/analysis/AnalysisNavigation.tsx",
        "src/features/papers/CorePaperList.tsx",
        "src/features/search/RecentQueries.tsx",
        "src/features/search/SourceHealth.tsx",
        "src/features/search/SourceHealthRow.tsx",
        "src/features/search/SourceHealthTable.tsx",
        "src/features/results/ResultViewTabs.tsx",
        "src/features/results/ExportActions.tsx",
        "src/charts/NetworkGraph.tsx",
        "src/charts/chartTokens.ts",
        "src/hooks/useWorkspace.ts",
        "src/lib/analysis.ts",
        "src/lib/sourceHealth.ts",
            "src/lib/paperMetadata.ts",
            "src/lib/paperCollection.ts",
        "src/lib/storage.ts",
        "src/types/api.ts",
    ]

    missing = [
        relative
        for relative in required_sources
        if not (FRONTEND_DIR / relative).exists()
    ]
    assert not missing, "Missing focused frontend modules: " + ", ".join(missing)


def test_frontend_components_stay_focused():
    oversized = []
    for path in (FRONTEND_DIR / "src").rglob("*.tsx"):
        line_count = len(path.read_text(encoding="utf-8").splitlines())
        if line_count > 380:
            oversized.append(
                f"{path.relative_to(FRONTEND_DIR)}:{line_count}"
            )

    assert not oversized, (
        "Frontend components should stay focused instead of growing "
        "oversized TSX files: " + ", ".join(oversized)
    )


def test_built_spa_entry_is_available_when_build_has_run():
    index_path = CODE_DIR / "web" / "static" / "dist" / "index.html"
    if not index_path.exists():
        pytest.skip("Frontend build has not run in this checkout")

    index = index_path.read_text(encoding="utf-8")
    assert 'id="root"' in index
    assert "文脉" in index
