"""Deterministic FastAPI server for browser acceptance."""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Sequence
import errno
import json
from pathlib import Path
import socket
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

import uvicorn

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.models import Paper
from src.utils.errors import ApiRequestError, RateLimitError
from web.app import create_app
from web.jobs import JobManager, PipelineRunner


FIXTURE_DIR = PROJECT_ROOT / "tests" / "fixtures"
STATIC_DIR = PROJECT_ROOT / "web" / "static" / "dist"
PRODUCTION_PORTS = frozenset({8000, 5173})
DEFAULT_ACCEPTANCE_PORT = 8043
ACCEPTANCE_API_VERSION = "batch-32-acceptance"


class AcceptanceServiceError(RuntimeError):
    """Raised when the fake-fetcher service would touch a production port."""


def validate_acceptance_port(port: int) -> None:
    """Reject invalid or production-reserved ports."""
    if isinstance(port, bool) or not isinstance(port, int):
        raise AcceptanceServiceError("验收服务端口必须是整数")
    if not 1 <= port <= 65535:
        raise AcceptanceServiceError("验收服务端口必须在 1 到 65535 之间")
    if port in PRODUCTION_PORTS:
        raise AcceptanceServiceError(
            f"端口 {port} 是正式服务保留端口；"
            "验收假 fetcher 服务禁止使用 8000/5173。"
        )


def ensure_acceptance_port_available(host: str, port: int) -> None:
    """Fail before Uvicorn starts if the isolated port is already occupied."""
    validate_acceptance_port(port)
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    probe = socket.socket(family, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        probe.bind((host, port))
        return
    except OSError as exc:
        if exc.errno not in {
            errno.EADDRINUSE,
            errno.EACCES,
            10013,
            10048,
        }:
            raise AcceptanceServiceError(
                f"无法检查验收端口 {host}:{port}：{exc}"
            ) from exc
    finally:
        probe.close()

    health = _read_health(host, port)
    if (
        health is not None
        and health.get("status") == "ok"
        and health.get("service") == "wenmai-api"
        and health.get("runtime") == "acceptance"
    ):
        raise AcceptanceServiceError(
            f"验收服务已运行在 http://{host}:{port}，请直接复用该服务。"
        )
    version = (
        str(health.get("version", "未知"))
        if isinstance(health, dict)
        else "未知"
    )
    runtime = (
        str(health.get("runtime", "未知"))
        if isinstance(health, dict)
        else "未知"
    )
    raise AcceptanceServiceError(
        f"端口 {host}:{port} 已被非验收服务占用"
        f"（version={version}, runtime={runtime}）。"
        "验收服务拒绝覆盖或复用其他服务，请换一个隔离端口。"
    )


def _read_health(host: str, port: int) -> dict[str, object] | None:
    display_host = f"[{host}]" if ":" in host else host
    try:
        with urlopen(
            f"http://{display_host}:{port}/api/health",
            timeout=0.75,
        ) as response:
            if response.status != 200:
                return None
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, OSError, ValueError, UnicodeDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _paper(
    paper_id: str,
    *,
    source: str,
    title: str,
    citation_count: int,
) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=f"10.5555/{paper_id}",
        title=title,
        year=2024,
        venue="Journal of Reliable Systems",
        authors=["Alice Chen", "Bo Liu"],
        keywords=["reliability", "observability", "retry"],
        abstract=(
            "A deterministic acceptance fixture for reliable research "
            "workflows and source recovery."
        ),
        citation_count=citation_count,
        source=[source],
        raw={"id": paper_id},
    )


def _low_quality_paper() -> Paper:
    return Paper(
        paper_id="acceptance-front-matter",
        doi="10.5555/acceptance-front-matter",
        title="IEEE Computer Society",
        year=2024,
        venue="Computer",
        authors=[],
        keywords=[],
        abstract=None,
        citation_count=0,
        source=["crossref"],
        raw={
            "title": ["IEEE Computer Society"],
            "publisher": (
                "Institute of Electrical and Electronics Engineers (IEEE)"
            ),
            "container-title": ["Computer"],
        },
    )


def build_manager(data_dir: Path) -> JobManager:
    calls: Counter[str] = Counter()

    def source_call(source: str, topic: str) -> int:
        key = f"{source}:{topic.casefold().strip()}"
        calls[key] += 1
        return calls[key]

    def apply_a3_topic_state(
        source: str,
        topic: str,
    ) -> list[Paper]:
        normalized = topic.casefold().strip()
        if "network restriction acceptance" in normalized:
            raise ApiRequestError(
                "NewConnectionError('[WinError 10013] "
                "access permissions denied')"
            )
        if "all sources rate limited acceptance" in normalized:
            raise RateLimitError(
                f"{source} acceptance fixture is temporarily limited"
            )
        if "empty result acceptance" in normalized:
            return []
        if "timeout acceptance" in normalized:
            time.sleep(1.2)
            return [
                _paper(
                    f"acceptance-timeout-{source}",
                    source=source,
                    title=f"Late timeout evidence from {source}",
                    citation_count=1,
                )
            ]
        if "cancel acceptance" in normalized:
            time.sleep(1.2)
            return [
                _paper(
                    f"acceptance-cancel-{source}",
                    source=source,
                    title=f"Late cancellation evidence from {source}",
                    citation_count=1,
                )
            ]
        return []

    def crossref_fetcher(
        topic: str,
        *_args,
        **_kwargs,
    ) -> list[Paper]:
        source_call("crossref", topic)
        terminal_state = apply_a3_topic_state("crossref", topic)
        if terminal_state:
            return terminal_state
        if "empty result acceptance" in topic.casefold():
            return []
        if "low quality acceptance" in topic.casefold():
            return [
                _paper(
                    "acceptance-low-quality-source",
                    source="crossref",
                    title="Stable crossref research evidence",
                    citation_count=8,
                ),
                _low_quality_paper(),
            ]
        return [
            _paper(
                "acceptance-stable",
                source="crossref",
                title="Stable crossref evidence for reliable recovery",
                citation_count=19,
            ),
            _low_quality_paper(),
        ]

    def openalex_fetcher(
        topic: str,
        *_args,
        **_kwargs,
    ) -> list[Paper]:
        call_number = source_call("openalex", topic)
        terminal_state = apply_a3_topic_state("openalex", topic)
        if terminal_state:
            return terminal_state
        if "empty result acceptance" in topic.casefold():
            return []
        if (
            "single source rate limit acceptance" in topic.casefold()
            and call_number == 1
        ):
            raise RateLimitError(
                "OpenAlex acceptance fixture is temporarily limited"
            )
        if "blocked retry" in topic.casefold():
            time.sleep(1.2)
            return [
                _paper(
                    "acceptance-blocked",
                    source="openalex",
                    title="Blocked retry conflict evidence",
                    citation_count=4,
                )
            ]
        if (
            "partial retry acceptance" in topic.casefold()
            and call_number == 1
        ):
            raise RateLimitError(
                "OpenAlex acceptance fixture is temporarily limited"
            )
        return [
            _paper(
                "acceptance-recovered",
                source="openalex",
                title="Recovered OpenAlex evidence after manual retry",
                citation_count=12,
            )
        ]

    def arxiv_fetcher(
        topic: str,
        *_args,
        **_kwargs,
    ) -> list[Paper]:
        source_call("arxiv", topic)
        terminal_state = apply_a3_topic_state("arxiv", topic)
        if terminal_state:
            return terminal_state
        if "empty result acceptance" in topic.casefold():
            return []
        return [
            _paper(
                "acceptance-arxiv-stable",
                source="arxiv",
                title="Stable arXiv evidence for final acceptance",
                citation_count=7,
            )
        ]

    return JobManager(
        data_dir=data_dir,
        runner=PipelineRunner(
            fetchers={
                "crossref": crossref_fetcher,
                "openalex": openalex_fetcher,
                "arxiv": arxiv_fetcher,
            },
            demo_fixture_dir=FIXTURE_DIR,
            source_start_interval_seconds=0.05,
        ),
        max_workers=2,
    )


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_ACCEPTANCE_PORT,
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(tempfile.mkdtemp(prefix="wenmai-batch25-acceptance-")),
    )
    args = parser.parse_args(argv)

    try:
        ensure_acceptance_port_available(args.host, args.port)
    except AcceptanceServiceError as exc:
        parser.error(str(exc))

    manager = build_manager(args.data_dir)
    app = create_app(
        job_manager=manager,
        static_dir=STATIC_DIR,
        api_version=ACCEPTANCE_API_VERSION,
        runtime_role="acceptance",
    )
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
