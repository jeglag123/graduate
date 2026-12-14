#!/usr/bin/env python3
"""Read-only structure and evidence checks for the thesis workspace.

Exit codes:
    0: Every checked artifact is present and valid.
    1: A structural, schema, reference, or evidence error was found.
    2: The B0 structure is valid, but later thesis artifacts are not ready.

The script never writes project files and uses UTF-8 explicitly.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


EXIT_READY = 0
EXIT_ERROR = 1
EXIT_PENDING = 2

STATUS_OK = "OK"
STATUS_PENDING = "PENDING"
STATUS_ERROR = "ERROR"

REQUIRED_DIRS = ("plan", "refs", "data", "content", "figures", "tools")
REQUIRED_FILES = (
    "README-build.md",
    "plan/STATE.md",
    "plan/skills-inventory.md",
    "tools/verify.py",
)

STATE_REQUIRED_TERMS = {
    "阶段：": "阶段标记",
    "当前批次：": "当前批次",
    "暂停": "暂停门禁",
    "完成项：": "完成项交接",
    "未完成项：": "未完成项交接",
    "风险：": "风险交接",
    "下一批前提：": "下一批前提",
}

INVENTORY_COLUMNS = (
    "category",
    "actual_name",
    "available",
    "smoke_task",
    "smoke_result",
    "fallback",
    "updated_at",
)

INVENTORY_CATEGORIES = (
    "计划分解",
    "文献检索",
    "元数据核对",
    "图分析",
    "科学可视化",
    "概念图像",
    "Word/文档",
    "完成前验证",
)

REF_HEADERS = (
    "key",
    "title",
    "authors",
    "year",
    "doi",
    "venue",
    "source",
    "source_id",
    "verified",
    "verified_at",
    "query_url",
)

EVIDENCE_HEADERS = (
    "evidence_id",
    "metric",
    "value",
    "unit",
    "source_file",
    "locator",
    "collected_at",
)

BANNED_TERMS = ("TODO", "待补充", "XXX", "大概", "可能显著")
TRUE_VALUES = {"1", "true", "yes", "y", "是"}

CITATION_PATTERN = re.compile(r"\[@([^\[\]\n]+)\]")
EVIDENCE_PATTERN = re.compile(r"\[E:([A-Za-z0-9][A-Za-z0-9._-]*)\]")
NUMBER_PATTERN = re.compile(r"(?<![\w.])(?:\d+(?:\.\d+)?)(?:%|‰)?")
URL_PATTERN = re.compile(r"https?://[^\s)>]+")
INLINE_CODE_PATTERN = re.compile(r"`[^`\n]*`")
FENCED_CODE_PATTERN = re.compile(r"```.*?```", re.DOTALL)
HTML_COMMENT_PATTERN = re.compile(r"<!--.*?-->", re.DOTALL)
STRUCTURAL_NUMBER_PATTERN = re.compile(
    r"(第\s*\d+\s*[章节篇]|图\s*\d+(?:[-.]\d+)*|表\s*\d+(?:[-.]\d+)*|"
    r"式\s*\(?\d+(?:[-.]\d+)*\)?|附录\s*[A-Za-z0-9一二三四五六七八九十]+)"
)
SENTENCE_SPLIT_PATTERN = re.compile(r"(?<=[。！？!?；;])")
CURRENT_BATCH_PATTERN = re.compile(r"当前批次[：:]\s*([^\n]+)")


@dataclass(frozen=True)
class CheckResult:
    check: str
    status: str
    message: str


class Report:
    def __init__(self) -> None:
        self.results: list[CheckResult] = []

    def add(self, check: str, status: str, message: str) -> None:
        self.results.append(CheckResult(check=check, status=status, message=message))

    def ok(self, check: str, message: str) -> None:
        self.add(check, STATUS_OK, message)

    def pending(self, check: str, message: str) -> None:
        self.add(check, STATUS_PENDING, message)

    def error(self, check: str, message: str) -> None:
        self.add(check, STATUS_ERROR, message)

    @property
    def errors(self) -> list[CheckResult]:
        return [item for item in self.results if item.status == STATUS_ERROR]

    @property
    def pending_items(self) -> list[CheckResult]:
        return [item for item in self.results if item.status == STATUS_PENDING]

    def exit_code(self) -> int:
        if self.errors:
            return EXIT_ERROR
        if self.pending_items:
            return EXIT_PENDING
        return EXIT_READY


def read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def check_structure(root: Path, report: Report) -> None:
    for name in REQUIRED_DIRS:
        path = root / name
        if path.is_dir():
            report.ok("structure", f"目录存在：{name}/")
        else:
            report.error("structure", f"缺少目录：{name}/")

    for name in REQUIRED_FILES:
        path = root / name
        if path.is_file():
            report.ok("structure", f"文件存在：{name}")
        else:
            report.error("structure", f"缺少文件：{name}")


def check_state(root: Path, report: Report) -> str:
    path = root / "plan" / "STATE.md"
    if not path.is_file():
        return ""
    try:
        text = read_utf8(path)
    except (OSError, UnicodeError) as exc:
        report.error("state", f"无法以 UTF-8 读取 STATE.md：{exc}")
        return ""

    missing = [label for term, label in STATE_REQUIRED_TERMS.items() if term not in text]
    if missing:
        report.error("state", "STATE.md 缺少字段：" + "、".join(missing))
    else:
        report.ok("state", "STATE.md 包含批次、门禁与四段交接字段")

    batch_match = CURRENT_BATCH_PATTERN.search(text)
    if not batch_match:
        report.error("state", "STATE.md 未找到“当前批次：...”")
        return ""

    current_batch = batch_match.group(1).strip().strip("*_` ")
    report.ok("state", f"当前论文批次：{current_batch}")
    return current_batch


def parse_markdown_table(lines: Iterable[str], required_columns: tuple[str, ...]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    header: list[str] | None = None
    for raw_line in lines:
        line = raw_line.strip()
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        normalized = [cell.strip("`* ").lower() for cell in cells]
        if all(column.lower() in normalized for column in required_columns):
            header = [cell.strip("`* ") for cell in cells]
            continue
        if header is None:
            continue
        if all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
            continue
        if len(cells) != len(header):
            continue
        row = dict(zip(header, cells))
        rows.append(row)
    return rows


def check_skills_inventory(root: Path, report: Report) -> None:
    path = root / "plan" / "skills-inventory.md"
    if not path.is_file():
        return
    try:
        text = read_utf8(path)
    except (OSError, UnicodeError) as exc:
        report.error("skills", f"无法以 UTF-8 读取技能清单：{exc}")
        return

    rows = parse_markdown_table(text.splitlines(), INVENTORY_COLUMNS)
    if not rows:
        report.error("skills", "技能清单缺少规定字段的 Markdown 表")
        return

    by_category: dict[str, dict[str, str]] = {}
    for row in rows:
        category = row.get("category", "").strip()
        if category:
            by_category[category] = row

    missing_categories = [category for category in INVENTORY_CATEGORIES if category not in by_category]
    if missing_categories:
        report.error("skills", "技能清单缺少类别：" + "、".join(missing_categories))
    else:
        report.ok("skills", f"技能清单覆盖 {len(INVENTORY_CATEGORIES)} 个 B0 能力类别")

    required_nonempty = (
        "actual_name",
        "available",
        "smoke_task",
        "smoke_result",
        "fallback",
        "updated_at",
    )
    for category in INVENTORY_CATEGORIES:
        row = by_category.get(category)
        if row is None:
            continue
        missing = [field for field in required_nonempty if not row.get(field, "").strip()]
        if missing:
            report.error("skills", f"{category} 缺少字段值：" + "、".join(missing))
        else:
            report.ok("skills", f"{category}：{row['actual_name']}，状态={row['available']}")


def load_csv(
    path: Path,
    label: str,
    required_headers: tuple[str, ...],
    report: Report,
) -> list[dict[str, str]] | None:
    if not path.is_file():
        report.pending(label, f"{path.name} 尚未创建（后续批次就绪项）")
        return None

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = tuple(reader.fieldnames or ())
            missing = [header for header in required_headers if header not in headers]
            if missing:
                report.error(label, f"{path.name} 缺少表头：" + "、".join(missing))
                return None
            rows = [dict(row) for row in reader]
    except (OSError, UnicodeError, csv.Error) as exc:
        report.error(label, f"无法读取 {path.name}：{exc}")
        return None

    report.ok(label, f"{path.name} 表头有效，共 {len(rows)} 行")
    return rows


def check_refs(root: Path, report: Report) -> dict[str, dict[str, str]] | None:
    rows = load_csv(root / "refs" / "refs_verified.csv", "refs", REF_HEADERS, report)
    if rows is None:
        return None

    by_key: dict[str, dict[str, str]] = {}
    for line_number, row in enumerate(rows, start=2):
        key = row.get("key", "").strip()
        if not key:
            report.error("refs", f"refs_verified.csv 第 {line_number} 行缺少 key")
            continue
        if key in by_key:
            report.error("refs", f"参考文献 key 重复：{key}")
            continue
        by_key[key] = row
        verified = row.get("verified", "").strip().lower() in TRUE_VALUES
        if verified:
            for field in ("title", "authors", "year", "source", "verified_at", "query_url"):
                if not row.get(field, "").strip():
                    report.error("refs", f"{key} 标记 verified=true 但 {field} 为空")

    verified_keys = {
        key for key, row in by_key.items() if row.get("verified", "").strip().lower() in TRUE_VALUES
    }
    report.ok("refs", f"有效 reference key {len(by_key)} 个，其中 verified=true {len(verified_keys)} 个")
    return by_key


def check_evidence(root: Path, report: Report) -> set[str] | None:
    rows = load_csv(root / "data" / "evidence.csv", "evidence", EVIDENCE_HEADERS, report)
    if rows is None:
        return None

    evidence_ids: set[str] = set()
    for line_number, row in enumerate(rows, start=2):
        evidence_id = row.get("evidence_id", "").strip()
        if not evidence_id:
            report.error("evidence", f"evidence.csv 第 {line_number} 行缺少 evidence_id")
            continue
        if evidence_id in evidence_ids:
            report.error("evidence", f"evidence_id 重复：{evidence_id}")
            continue
        evidence_ids.add(evidence_id)
        for field in ("metric", "value", "unit", "source_file", "locator", "collected_at"):
            if not row.get(field, "").strip():
                report.error("evidence", f"{evidence_id} 的 {field} 为空")

    report.ok("evidence", f"evidence_id 共 {len(evidence_ids)} 个")
    return evidence_ids


def markdown_files(root: Path) -> list[Path]:
    content_root = root / "content"
    if not content_root.is_dir():
        return []
    return sorted(path for path in content_root.rglob("*.md") if path.is_file())


def check_banned_terms(path: Path, text: str, report: Report) -> None:
    lowered = text.lower()
    for term in BANNED_TERMS:
        needle = term.lower()
        start = 0
        while True:
            index = lowered.find(needle, start)
            if index < 0:
                break
            line_number = text.count("\n", 0, index) + 1
            report.error(
                "content-language",
                f"{path.name}:{line_number} 出现禁用词 {term}",
            )
            start = index + len(needle)


def citation_keys(text: str) -> set[str]:
    keys: set[str] = set()
    for match in CITATION_PATTERN.finditer(text):
        for raw_key in match.group(1).split(";"):
            key = raw_key.strip().lstrip("@").strip()
            if key:
                keys.add(key)
    return keys


def evidence_ids(text: str) -> set[str]:
    return {match.group(1) for match in EVIDENCE_PATTERN.finditer(text)}


def check_numbers_have_evidence(name: str, text: str, report: Report) -> None:
    stripped = FENCED_CODE_PATTERN.sub("", text)
    stripped = HTML_COMMENT_PATTERN.sub("", stripped)
    paragraphs = re.split(r"\n\s*\n", stripped)
    for paragraph in paragraphs:
        if not paragraph.strip() or paragraph.lstrip().startswith("#"):
            continue
        paragraph = INLINE_CODE_PATTERN.sub("", paragraph)
        paragraph = URL_PATTERN.sub("", paragraph)
        paragraph = re.sub(r"\]\([^)]*\)", "]", paragraph)
        paragraph = STRUCTURAL_NUMBER_PATTERN.sub("", paragraph)
        for sentence in SENTENCE_SPLIT_PATTERN.split(paragraph):
            if not sentence.strip():
                continue
            has_evidence = bool(EVIDENCE_PATTERN.search(sentence))
            number_probe = STRUCTURAL_NUMBER_PATTERN.sub("", sentence)
            number_probe = CITATION_PATTERN.sub("", number_probe)
            number_probe = EVIDENCE_PATTERN.sub("", number_probe)
            number_probe = re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", "", number_probe)
            numbers = NUMBER_PATTERN.findall(number_probe)
            if numbers and not has_evidence:
                report.error(
                    "content-evidence",
                    f"{name}: 数字 {', '.join(numbers[:4])} 所在句缺少 [E:...] 标记",
                )


def check_content(
    root: Path,
    current_batch: str,
    refs: dict[str, dict[str, str]] | None,
    evidence: set[str] | None,
    report: Report,
) -> None:
    files = markdown_files(root)
    if not files:
        if current_batch.startswith("B0"):
            report.pending("content", "content/ 尚无 Markdown 正文（B0 按门禁未启动 B01）")
        else:
            report.pending("content", "content/ 尚无 Markdown 正文")
        return

    if current_batch.startswith("B0"):
        names = ", ".join(path.name for path in files)
        report.error("content", f"当前批次为 B0，但 content/ 已出现正文文件：{names}")

    files_ok = 0
    cited_keys: set[str] = set()
    cited_evidence: set[str] = set()
    for path in files:
        try:
            text = read_utf8(path)
        except (OSError, UnicodeError) as exc:
            report.error("content", f"无法读取 {path.name}：{exc}")
            continue
        files_ok += 1
        check_banned_terms(path, text, report)
        check_numbers_have_evidence(path.name, text, report)
        cited_keys.update(citation_keys(text))
        cited_evidence.update(evidence_ids(text))

    if files_ok:
        report.ok("content", f"已扫描 {files_ok} 个 Markdown 正文文件")

    if cited_keys:
        if refs is None:
            report.pending("content-refs", f"正文引用 {len(cited_keys)} 个 key，但 refs_verified.csv 未就绪")
        else:
            verified_keys = {
                key
                for key, row in refs.items()
                if row.get("verified", "").strip().lower() in TRUE_VALUES
            }
            missing = sorted(cited_keys.difference(refs))
            unverified = sorted(cited_keys.intersection(refs).difference(verified_keys))
            if missing:
                report.error("content-refs", "正文引用不存在的 key：" + "、".join(missing))
            if unverified:
                report.error("content-refs", "正文引用未 verified=true 的 key：" + "、".join(unverified))
            if not missing and not unverified:
                report.ok("content-refs", f"正文引用 key 全部存在且已验证：{len(cited_keys)} 个")
    else:
        report.ok("content-refs", "正文当前未发现 [@key] 引用")

    if cited_evidence:
        if evidence is None:
            report.pending("content-evidence", f"正文使用 {len(cited_evidence)} 个证据 ID，但 evidence.csv 未就绪")
        else:
            missing = sorted(cited_evidence.difference(evidence))
            if missing:
                report.error("content-evidence", "正文引用不存在的 evidence_id：" + "、".join(missing))
            else:
                report.ok("content-evidence", f"正文证据标记全部存在：{len(cited_evidence)} 个")


def check_readme(root: Path, report: Report) -> None:
    path = root / "README-build.md"
    if not path.is_file():
        return
    try:
        text = read_utf8(path)
    except (OSError, UnicodeError) as exc:
        report.error("build-readme", f"无法读取 README-build.md：{exc}")
        return
    required = ("目录", "环境", "校验", "构建入口")
    missing = [term for term in required if term not in text]
    if missing:
        report.error("build-readme", "README-build.md 缺少：" + "、".join(missing))
    else:
        report.ok("build-readme", "README-build.md 包含目录、环境、校验和构建入口占位")


def print_text_report(report: Report, root: Path) -> None:
    print("Research Atlas thesis verifier (read-only)")
    print(f"Root: {root}")
    print()
    for result in report.results:
        print(f"[{result.status:<7}] {result.check:<20} {result.message}")
    print()
    print(
        "Summary: "
        f"OK={sum(item.status == STATUS_OK for item in report.results)}, "
        f"PENDING={len(report.pending_items)}, "
        f"ERROR={len(report.errors)}"
    )
    exit_code = report.exit_code()
    if exit_code == EXIT_ERROR:
        print("RESULT: ERROR - fix structural or evidence failures before continuing.")
    elif exit_code == EXIT_PENDING:
        print("RESULT: PENDING - B0 structure is valid; later thesis artifacts are not ready.")
    else:
        print("RESULT: READY - all checked thesis artifacts are present and valid.")
    print("Exit codes: 0=ready, 1=error, 2=pending later artifacts.")


def print_json_report(report: Report, root: Path) -> None:
    payload = {
        "root": str(root),
        "exit_code": report.exit_code(),
        "summary": {
            "ok": sum(item.status == STATUS_OK for item in report.results),
            "pending": len(report.pending_items),
            "error": len(report.errors),
        },
        "results": [asdict(item) for item in report.results],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def build_report(root: Path) -> Report:
    report = Report()
    check_structure(root, report)
    current_batch = check_state(root, report)
    check_skills_inventory(root, report)
    refs = check_refs(root, report)
    evidence = check_evidence(root, report)
    check_content(root, current_batch, refs, evidence, report)
    check_readme(root, report)
    return report


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Read-only B0/thesis structure and evidence verifier",
        epilog="Exit codes: 0 ready, 1 error, 2 pending later artifacts.",
    )
    parser.add_argument("--json", action="store_true", help="emit a machine-readable JSON report")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    report = build_report(root)
    if args.json:
        print_json_report(report, root)
    else:
        print_text_report(report, root)
    return report.exit_code()


if __name__ == "__main__":
    sys.exit(main())
