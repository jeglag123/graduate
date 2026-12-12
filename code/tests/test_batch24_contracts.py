from __future__ import annotations

import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import time

import pytest
from fastapi.testclient import TestClient

import src.utils.errors as platform_errors
from src.apis import (
    fetch_arxiv_papers,
    fetch_crossref_papers,
    fetch_openalex_papers,
    fetch_semantic_scholar_papers,
)
from src.models import Citation, Paper
from src.pipeline import run_pipeline
from src.processing import align_authors, apply_quality_gate
from src.utils.cache import ResponseCache
from src.utils.export import export_report
from web.app import create_app
from web.jobs import (
    JobManager,
    JobRetryConflictError,
    PipelineRunner,
)
from web.serializers import serialize_pipeline_result


CODE_DIR = Path(__file__).resolve().parents[1]
FIXTURE_DIR = Path(__file__).parent / "fixtures"


def make_paper(
    paper_id: str,
    *,
    title: str | None = None,
    doi: str | None = None,
    authors: list[str] | None = None,
    abstract: str | None = "A peer-reviewed research paper.",
    keywords: list[str] | None = None,
    citation_count: int = 4,
    source: str = "crossref",
    year: int = 2024,
) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=doi,
        title=title or f"Reliable research paper {paper_id}",
        year=year,
        venue="Journal of Reliable Systems",
        authors=["Alice Chen"] if authors is None else authors,
        keywords=["reliability"] if keywords is None else keywords,
        abstract=abstract,
        citation_count=citation_count,
        source=[source],
        raw={"id": paper_id},
    )


def wait_for_job(
    manager: JobManager,
    job_id: str,
    timeout: float = 4.0,
):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        record = manager.get_job(job_id)
        if record.is_terminal:
            return record
        time.sleep(0.01)
    raise AssertionError(f"job {job_id} did not finish")


def test_index_title_with_research_evidence_is_not_filtered():
    paper = make_paper(
        "index-research",
        title="Index",
        authors=["Ada Lovelace"],
        keywords=["indexing", "retrieval"],
        citation_count=42,
    )

    result = apply_quality_gate([paper])

    assert [item.paper_id for item in result.papers] == [
        "index-research"
    ]
    assert result.filtered_papers == []


@pytest.mark.parametrize(
    ("title", "reason"),
    [
        ("Copyright 2024 IEEE", "front_matter"),
        (
            "Front Cover - IEEE Computer Society",
            "cover_page",
        ),
        (
            "Untitled Crossref record",
            "placeholder_title",
        ),
    ],
)
def test_quality_gate_recognizes_front_matter_variants(
    title: str,
    reason: str,
):
    paper = make_paper(
        f"variant-{reason}",
        title=title,
        authors=[],
        abstract=None,
        keywords=[],
        citation_count=0,
    )

    result = apply_quality_gate([paper])

    assert result.papers == []
    assert result.reason_counts[reason] == 1


def test_placeholder_title_with_evidence_is_retained_and_flagged():
    paper = make_paper(
        "placeholder-with-evidence",
        title="Untitled OpenAlex record",
        authors=["Grace Hopper"],
        citation_count=7,
    )

    result = apply_quality_gate([paper])

    assert len(result.papers) == 1
    assert "placeholder_title" in result.papers[0].quality_flags


def test_task_result_and_report_use_explicit_count_semantics(tmp_path):
    shared_crossref = make_paper(
        "crossref:shared",
        title="Shared reliability study",
        doi="10.1000/shared",
        source="crossref",
    )
    shared_openalex = make_paper(
        "openalex:shared",
        title="Shared reliability study",
        doi="10.1000/shared",
        source="openalex",
    )
    second_openalex = make_paper(
        "openalex:second",
        title="Second reliability study",
        doi="10.1000/second",
        authors=["Bob Jones"],
        source="openalex",
    )
    filtered_front_matter = make_paper(
        "crossref:front",
        title="Front Cover - IEEE Computer Society",
        doi="10.1109/front",
        authors=[],
        abstract=None,
        keywords=[],
        citation_count=0,
        source="crossref",
    )

    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={
                "crossref": lambda *_args, **_kwargs: [
                    shared_crossref,
                    filtered_front_matter,
                ],
                "openalex": lambda *_args, **_kwargs: [
                    shared_openalex,
                    second_openalex,
                ],
            },
            demo_fixture_dir=FIXTURE_DIR,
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
                "topic": "count semantics",
                "start_year": 2024,
                "end_year": 2024,
                "sources": ["crossref", "openalex"],
                "limit_per_source": 2,
                "timeout_seconds": 2,
            },
        )
        job_id = created.json()["job_id"]
        finished = wait_for_job(manager, job_id)
        task = client.get(f"/api/jobs/{job_id}").json()
        result = client.get(f"/api/jobs/{job_id}/result").json()

        crossref_task = next(
            source
            for source in task["sources"]
            if source["source"] == "crossref"
        )
        crossref_result = next(
            source
            for source in result["sources"]
            if source["source"] == "crossref"
        )

        assert finished.status == "completed"
        assert crossref_task["fetched_count"] == 2
        assert crossref_task["quality_retained_count"] == 1
        assert crossref_task["deduplicated_count"] == 1
        assert "paper_count" not in crossref_task
        assert crossref_result["fetched_count"] == 2
        assert crossref_result["quality_retained_count"] == 1
        assert crossref_result["deduplicated_count"] == 1

        assert result["summary"]["fetched_count"] == 4
        assert result["summary"]["quality_retained_count"] == 3
        assert result["summary"]["deduplicated_count"] == 2
        assert result["quality_report"]["total_fetched_count"] == 4
        assert (
            result["quality_report"]["total_quality_retained_count"]
            == 3
        )
        assert result["quality_report"]["total_deduplicated_count"] == 2
        assert result["totals"]["papers"] == 2

        report = client.get(f"/api/jobs/{job_id}/report?format=csv")
        rows = list(
            csv.DictReader(
                io.StringIO(report.text.lstrip("\ufeff"))
            )
        )
        summary = {
            row["item"]: row["value"]
            for row in rows
            if row["section"] == "统计摘要"
        }
        assert summary["抓取记录"] == "4"
        assert summary["质量保留记录"] == "3"
        assert summary["去重后论文"] == "2"
    finally:
        manager.shutdown()


def test_public_result_never_references_papers_outside_returned_window():
    papers = [
        make_paper(
            f"paper-{index:04d}",
            title=f"Boundary study {index:04d}",
            doi=f"10.1000/boundary-{index:04d}",
            authors=[f"Author {index:04d}"],
            keywords=[f"keyword {index:04d}"],
        )
        for index in range(501)
    ]
    result = run_pipeline(
        "public boundary",
        2024,
        2024,
        papers,
        citations=[
            Citation(
                citation_id="outside-to-inside",
                source_paper_id="paper-0500",
                target_paper_id="paper-0000",
                source="crossref",
            )
        ],
    )

    payload = serialize_pipeline_result(result)
    returned_ids = {
        paper["paper_id"] for paper in payload["papers"]
    }

    assert len(payload["papers"]) == 500
    assert all(
        citation["citing_paper_id"] in returned_ids
        and citation["cited_paper_id"] in returned_ids
        for citation in payload["citations"]
    )
    assert all(
        set(author["paper_ids"]) <= returned_ids
        for author in payload["authors"]
    )
    assert all(
        set(venue["paper_ids"]) <= returned_ids
        for venue in payload["venues"]
    )
    assert all(
        set(keyword["paper_ids"]) <= returned_ids
        for keyword in payload["keywords"]
    )
    for graph_name in ("keywords", "citations"):
        node_ids = {
            str(node["node_id"])
            for node in payload["graphs"][graph_name]["nodes"]
        }
        for node in payload["graphs"][graph_name]["nodes"]:
            if node.get("paper_ids"):
                assert set(node["paper_ids"]) <= returned_ids
        assert all(
            edge["source"] in node_ids
            and edge["target"] in node_ids
            for edge in payload["graphs"][graph_name]["edges"]
        )
    assert all(
        set(suggestion["representative_paper_ids"]) <= returned_ids
        for suggestion in payload["suggestions"]
    )
    assert payload["totals"]["papers"] == 501
    assert payload["totals"]["authors"] >= 501


def test_retry_missing_snapshot_returns_explicit_conflict(tmp_path):
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={
                "crossref": lambda *_args, **_kwargs: [
                    make_paper("successful-paper")
                ],
                "openalex": lambda *_args, **_kwargs: (
                    _raise_runtime("temporary source failure")
                ),
            },
            demo_fixture_dir=FIXTURE_DIR,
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
                "topic": "snapshot conflict",
                "start_year": 2024,
                "end_year": 2024,
                "sources": ["crossref", "openalex"],
                "limit_per_source": 1,
                "timeout_seconds": 2,
            },
        )
        job_id = created.json()["job_id"]
        wait_for_job(manager, job_id)
        manager.store.retry_snapshot_path(job_id).unlink()

        with pytest.raises(JobRetryConflictError) as caught:
            manager.retry_failed(job_id)
        assert caught.value.code == "retry_snapshot_unavailable"

        response = client.post(f"/api/jobs/{job_id}/retry-failed")
        assert response.status_code == 409
        assert (
            response.json()["detail"]["code"]
            == "retry_snapshot_unavailable"
        )
    finally:
        manager.shutdown()


def test_csv_report_neutralizes_formula_cells(tmp_path):
    paper = make_paper(
        "formula-paper",
        title="=HYPERLINK(\"https://example.test\")",
        authors=["+SUM(1,1)", "-2+3", "@malicious"],
    )
    result = run_pipeline(
        "=topic-formula",
        2024,
        2024,
        [paper],
    )
    result.errors["trend"] = "=error-formula"

    path = export_report(result, "csv", output_dir=tmp_path)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    assert rows
    for row in rows:
        for value in row.values():
            assert not value.startswith(("=", "+", "-", "@"))
    assert any(
        row["item"] == "'+SUM(1,1)"
        for row in rows
        if row["section"] == "作者与机构"
    )
    assert any(
        row["details"] == "'=error-formula"
        for row in rows
        if row["section"] == "分析状态"
    )


class DummyResponse:
    def __init__(
        self,
        status_code: int,
        payload: object,
        *,
        headers: dict[str, str] | None = None,
        text: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.payload = payload
        self.headers = dict(headers or {})
        self.text = text or ""

    def json(self):
        return self.payload


class RecordingSession:
    def __init__(self, responses: list[object]) -> None:
        self.responses = list(responses)
        self.calls: list[dict[str, object]] = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append(
            {
                "url": url,
                "params": dict(params or {}),
                "headers": dict(headers or {}),
                "timeout": timeout,
            }
        )
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def _crossref_response() -> DummyResponse:
    return DummyResponse(
        200,
        {
            "status": "ok",
            "message": {
                "total-results": 2,
                "items": [
                    {
                        "DOI": "10.1000/adapter-1",
                        "title": ["Adapter paper"],
                        "author": [
                            {"given": "Ada", "family": "Lovelace"}
                        ],
                        "issued": {"date-parts": [[2024]]},
                    }
                ],
                "next-cursor": "next-page",
            },
        },
    )


def _openalex_response() -> DummyResponse:
    return DummyResponse(
        200,
        {
            "meta": {"next_cursor": "next-page"},
            "results": [
                {
                    "id": "https://openalex.org/W1",
                    "doi": "https://doi.org/10.1000/adapter-2",
                    "title": "Adapter paper",
                    "publication_year": 2024,
                    "cited_by_count": 2,
                    "authorships": [
                        {
                            "author": {"display_name": "Ada Lovelace"},
                            "institutions": [],
                        }
                    ],
                }
            ],
        },
    )


def _semantic_scholar_response() -> DummyResponse:
    return DummyResponse(
        200,
        {
            "total": 2,
            "offset": 0,
            "next": 1,
            "data": [
                {
                    "paperId": "a" * 40,
                    "title": "Adapter paper",
                    "year": 2024,
                    "venue": "Journal",
                    "authors": [{"name": "Ada Lovelace"}],
                    "externalIds": {"DOI": "10.1000/adapter-3"},
                    "citationCount": 1,
                }
            ],
        },
    )


def _arxiv_response() -> DummyResponse:
    return DummyResponse(
        200,
        {},
        text=(
            '<feed xmlns="http://www.w3.org/2005/Atom">'
            '<entry><id>http://arxiv.org/abs/2401.00001v1</id>'
            "<title>Adapter paper</title>"
            "<summary>Research summary.</summary>"
            "<published>2024-01-01T00:00:00Z</published>"
            "<author><name>Ada Lovelace</name></author>"
            "</entry></feed>"
        ),
    )


def _adapter_cases() -> list[
    tuple[
        object,
        dict[str, object],
        callable,
    ]
]:
    return [
        (
            fetch_crossref_papers,
            {},
            _crossref_response,
        ),
        (
            fetch_openalex_papers,
            {},
            _openalex_response,
        ),
        (
            fetch_semantic_scholar_papers,
            {"api_key": None},
            _semantic_scholar_response,
        ),
        (
            fetch_arxiv_papers,
            {},
            _arxiv_response,
        ),
    ]


@pytest.mark.parametrize(
    ("fetcher", "extra", "_response_factory"),
    _adapter_cases(),
)
def test_adapters_do_not_request_after_absolute_deadline(
    tmp_path,
    fetcher,
    extra,
    _response_factory,
):
    session = RecordingSession([])
    with pytest.raises(Exception) as caught:
        fetcher(
            "adapter deadline",
            2024,
            2024,
            2,
            session=session,
            cache=ResponseCache(tmp_path),
            deadline=time.monotonic() - 1,
            **extra,
        )

    assert getattr(
        platform_errors,
        "DeadlineExceededError",
        None,
    ) is not None
    assert isinstance(
        caught.value,
        platform_errors.DeadlineExceededError,
    )
    assert session.calls == []


@pytest.mark.parametrize(
    ("fetcher", "extra", "response_factory"),
    _adapter_cases(),
)
def test_adapters_do_not_retry_after_cancellation(
    tmp_path,
    fetcher,
    extra,
    response_factory,
):
    first_response = (
        DummyResponse(500, {})
        if fetcher is not fetch_semantic_scholar_papers
        else DummyResponse(429, {}, headers={"Retry-After": "0"})
    )
    session = RecordingSession([first_response])

    def stop_requested() -> bool:
        return bool(session.calls)

    with pytest.raises(Exception) as caught:
        fetcher(
            "adapter cancellation",
            2024,
            2024,
            2,
            session=session,
            cache=ResponseCache(tmp_path),
            max_retries=2,
            retry_delay=0,
            stop_requested=stop_requested,
            **extra,
        )

    assert getattr(
        platform_errors,
        "OperationCancelledError",
        None,
    ) is not None
    assert isinstance(
        caught.value,
        platform_errors.OperationCancelledError,
    )
    assert len(session.calls) == 1


@pytest.mark.parametrize(
    ("fetcher", "extra", "response_factory"),
    [
        (
            fetch_crossref_papers,
            {},
            _crossref_response,
        ),
        (
            fetch_openalex_papers,
            {},
            _openalex_response,
        ),
        (
            fetch_semantic_scholar_papers,
            {"api_key": None},
            _semantic_scholar_response,
        ),
    ],
)
def test_paginated_adapters_do_not_request_next_page_after_cancel(
    tmp_path,
    fetcher,
    extra,
    response_factory,
):
    session = RecordingSession([response_factory()])

    def stop_requested() -> bool:
        return bool(session.calls)

    with pytest.raises(platform_errors.OperationCancelledError):
        fetcher(
            "adapter pagination cancellation",
            2024,
            2024,
            2,
            session=session,
            cache=ResponseCache(tmp_path),
            stop_requested=stop_requested,
            **extra,
        )

    assert len(session.calls) == 1


def test_author_suspected_links_stop_when_cancelled():
    papers = [
        make_paper(
            f"paper-{index:04d}",
            authors=[f"Researcher {index:04d}"],
        )
        for index in range(2000)
    ]
    checks = 0

    def check_stop() -> None:
        nonlocal checks
        checks += 1
        if checks >= 3:
            error_type = getattr(
                platform_errors,
                "OperationCancelledError",
                None,
            )
            assert error_type is not None
            raise error_type("cancelled")

    with pytest.raises(Exception) as caught:
        align_authors(papers, check_stop=check_stop)

    assert isinstance(
        caught.value,
        platform_errors.OperationCancelledError,
    )
    assert checks <= 100


@pytest.mark.parametrize("author_count", [2000, 5000])
def test_suspected_author_linking_scales_to_api_limit(author_count: int):
    script = "\n".join(
        [
            "import json",
            "import time",
            "from src.models import Paper",
            "from src.processing import align_authors",
            "count = " + str(author_count),
            "papers = [",
            "    Paper(",
            "        paper_id=f'paper-{index:05d}',",
            "        doi=None,",
            "        title=f'Paper {index}',",
            "        year=2024,",
            "        authors=[f'Given{index} Family{index:05d}'],",
            "        source=['crossref'],",
            "        raw={'author': [{'given': f'Given{index}',",
            "            'family': f'Family{index:05d}'}]},",
            "    )",
            "    for index in range(count)",
            "]",
            "started = time.perf_counter()",
            "authors = align_authors(papers)",
            "elapsed = time.perf_counter() - started",
            "print(json.dumps({",
            "    'count': len(authors),",
            "    'elapsed': elapsed,",
            "    'suspected': sum(bool(item.suspected_author_ids)",
            "        for item in authors),",
            "}))",
        ]
    )

    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=CODE_DIR,
        capture_output=True,
        text=True,
        timeout=5.0,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    payload = json.loads(completed.stdout)
    assert payload["count"] == author_count
    assert payload["suspected"] == 0
    assert payload["elapsed"] < 5.0


def _raise_runtime(message: str):
    raise RuntimeError(message)


def test_api_fingerprint_advances_to_batch25(tmp_path):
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
        assert response.json()["version"] == "batch-25"
        assert response.json()["runtime"] == "production"
    finally:
        manager.shutdown()
