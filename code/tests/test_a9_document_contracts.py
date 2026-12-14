from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote


REPO_ROOT = Path(__file__).resolve().parents[2]

ACTIVE_DOCS = {
    "AGENT.md",
    "README.md",
    "DESIGN.md",
    "code/README.md",
    "doc/PROJECT_STATUS.md",
    "doc/FINAL_ACCEPTANCE.md",
    "doc/USER_GUIDE.md",
    "doc/DEMO_SCRIPT.md",
    "doc/DOC_INDEX.md",
    "doc/CHANGELOG.md",
}

LINK_RE = re.compile(r"!?\[[^\]]*]\(([^)]+)\)")
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def read(relative: str) -> str:
    return (REPO_ROOT / relative).read_text(encoding="utf-8")


def test_a9_active_document_set_and_size_limits() -> None:
    assert len(ACTIVE_DOCS) == 10
    assert all((REPO_ROOT / path).is_file() for path in ACTIVE_DOCS)

    for removed in (
        "PRODUCT.md",
        "doc/DEVELOPMENT_WORKFLOW.md",
        "doc/SKILL_EXECUTION_GUIDE.md",
    ):
        assert not (REPO_ROOT / removed).exists()

    assert len(read("README.md").splitlines()) <= 200
    assert len(read("doc/DOC_INDEX.md").splitlines()) <= 120


def test_a9_agent_retains_batch_and_git_safety_rules() -> None:
    agent = read("AGENT.md")
    for required in (
        "阶段 A 批次串行执行",
        "保留用户、并行批次和未知来源的无关改动",
        "git reset --hard",
        "不得把无关文件卷入提交",
        ".tmp/",
        "提交后工作树必须干净",
    ):
        assert required in agent


def test_a9_archive_snapshots_are_marked_non_authoritative() -> None:
    snapshots = {
        "doc/archive/history/PRODUCT_A8.md": "当前产品定位",
        "doc/archive/history/PROJECT_STATUS_A5_A8.md": "不再承担当前状态",
        "doc/archive/history/FINAL_ACCEPTANCE_A6_A8.md": "仅用于历史审计",
        "doc/archive/history/DEVELOPMENT_WORKFLOW_A8.md": "不再作为活动工作流",
        "doc/archive/history/SKILL_EXECUTION_GUIDE_A8.md": "不再作为活动指南",
        "doc/archive/design/DESIGN_A8_FULL.md": "当前设计契约",
        "doc/archive/audit/CODE_README_A8.md": "当前运行、API、数据契约",
    }
    for path, marker in snapshots.items():
        assert marker in read(path)

    archived_status = read("doc/archive/history/PROJECT_STATUS_A5_A8.md")
    assert "A8 当时开发流程" in archived_status
    assert "当前开发流程" not in archived_status


def test_a9_final_acceptance_keeps_only_current_a9_evidence() -> None:
    acceptance = read("doc/FINAL_ACCEPTANCE.md")
    assert "c83d26c163e44adbb36921e120860d2a" in acceptance
    assert "FINAL_ACCEPTANCE_A6_A8.md" in acceptance
    assert "cb22ded5e6664e0e8000ea4c762855ab" not in acceptance
    assert "01a273ed-359d-7eb1-9379-0e209f9492d9" not in acceptance


def test_a9_markdown_relative_links_resolve() -> None:
    failures: list[str] = []
    excluded = {".git", "node_modules", ".tmp", "dist", "build"}
    for markdown in REPO_ROOT.rglob("*.md"):
        if excluded.intersection(markdown.parts):
            continue
        text = markdown.read_text(encoding="utf-8")
        for match in LINK_RE.finditer(text):
            raw = match.group(1).strip()
            if raw.startswith("<") and ">" in raw:
                destination = raw[1 : raw.index(">")]
            else:
                destination = raw.split(maxsplit=1)[0]
            destination = unquote(destination)
            if (
                not destination
                or destination.startswith("#")
                or destination.startswith("/")
                or SCHEME_RE.match(destination)
            ):
                continue
            target = (
                markdown.parent / destination.split("#", 1)[0]
            ).resolve()
            if not target.exists():
                failures.append(
                    f"{markdown.relative_to(REPO_ROOT)} -> {destination}"
                )
    assert failures == []
