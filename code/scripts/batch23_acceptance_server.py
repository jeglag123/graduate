"""Deterministic FastAPI server for Batch 24 browser acceptance."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys
import tempfile
import time

import uvicorn

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.models import Paper
from src.utils.errors import RateLimitError
from web.app import create_app
from web.jobs import JobManager, PipelineRunner


FIXTURE_DIR = PROJECT_ROOT / "tests" / "fixtures"
STATIC_DIR = PROJECT_ROOT / "web" / "static" / "dist"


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

    def crossref_fetcher(
        topic: str,
        *_args,
        **_kwargs,
    ) -> list[Paper]:
        calls["crossref"] += 1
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
        calls["openalex"] += 1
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
        if calls["openalex"] == 1:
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

    return JobManager(
        data_dir=data_dir,
        runner=PipelineRunner(
            fetchers={
                "crossref": crossref_fetcher,
                "openalex": openalex_fetcher,
            },
            demo_fixture_dir=FIXTURE_DIR,
        ),
        max_workers=2,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8043)
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(tempfile.mkdtemp(prefix="wenmai-batch24-")),
    )
    args = parser.parse_args()

    manager = build_manager(args.data_dir)
    app = create_app(job_manager=manager, static_dir=STATIC_DIR)
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
