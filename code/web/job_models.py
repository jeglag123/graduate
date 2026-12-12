"""Task state models and shared lifecycle helpers for the web API."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import os
from pathlib import Path
import time
from typing import TYPE_CHECKING, Any, Mapping

from src.utils.errors import (
    CooperativeStop,
    RateLimitError,
    ValidationError,
)

if TYPE_CHECKING:
    from web.jobs import JobManager


ACTIVE_STATUSES = frozenset({"queued", "running"})
TERMINAL_STATUSES = frozenset(
    {"completed", "partial", "failed", "cancelled", "timed_out"}
)
SOURCE_ACTIVE_STATUSES = frozenset({"queued", "running"})
DEFAULT_JOB_TIMEOUT_SECONDS = 30.0

RESTRICTED_NETWORK_CODE = "network_restricted"
RATE_LIMITED_CODE = "rate_limited"
RESTRICTED_NETWORK_MESSAGE = (
    "当前环境限制了外部学术 API 的网络访问。请在普通 PowerShell 中从仓库"
    "根目录运行 code\\start.ps1；如果系统仍拦截套接字，请使用离线 demo "
    "完成功能验收。"
)
RATE_LIMITED_MESSAGE = (
    "上游学术 API 触发限流，请稍后重试该来源。"
)
_RESTRICTED_NETWORK_MARKERS = (
    "winerror 10013",
    "access permissions",
    "访问权限不允许",
    "访问套接字的尝试",
)


class JobError(CooperativeStop):
    """Base class for expected job API failures."""


class JobNotFoundError(JobError):
    """Raised when a requested job does not exist."""


class JobResultUnavailableError(JobError):
    """Raised when a terminal job has no downloadable result."""


class JobRetryConflictError(JobError):
    """Raised when a job cannot create a failed-source retry."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "retry_unavailable",
    ) -> None:
        super().__init__(message)
        self.code = code


class JobCancelledError(JobError):
    """Raised internally when a runner observes cancellation."""


class JobTimedOutError(JobError):
    """Raised internally when the total task budget expires."""


@dataclass
class SourceProgressState:
    """Mutable per-source state persisted with the job."""

    source: str
    status: str = "queued"
    fetched_count: int = 0
    quality_retained_count: int = 0
    deduplicated_count: int = 0
    filtered_count: int = 0
    filter_reasons: dict[str, int] = field(default_factory=dict)
    elapsed_seconds: float | None = None
    elapsed_ms: float | None = None
    retryable: bool = False
    error: str | None = None
    error_code: str | None = None
    _started_monotonic: float | None = field(default=None, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "status": self.status,
            "fetched_count": self.fetched_count,
            "quality_retained_count": self.quality_retained_count,
            "deduplicated_count": self.deduplicated_count,
            "filtered_count": self.filtered_count,
            "filter_reasons": dict(sorted(self.filter_reasons.items())),
            "elapsed_seconds": self.elapsed_seconds,
            "elapsed_ms": self.elapsed_ms,
            "retryable": self.retryable,
            "error": self.error,
            "error_code": self.error_code,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SourceProgressState":
        fetched_count = int(
            data.get(
                "fetched_count",
                int(data.get("paper_count", 0))
                + int(data.get("filtered_count", 0)),
            )
        )
        quality_retained_count = int(
            data.get(
                "quality_retained_count",
                data.get(
                    "retained_count",
                    data.get("paper_count", 0),
                ),
            )
        )
        return cls(
            source=str(data["source"]),
            status=str(data.get("status", "queued")),
            fetched_count=max(0, fetched_count),
            quality_retained_count=max(0, quality_retained_count),
            deduplicated_count=max(
                0,
                int(data.get("deduplicated_count", 0)),
            ),
            filtered_count=int(data.get("filtered_count", 0)),
            filter_reasons={
                str(reason): int(count)
                for reason, count in (
                    data.get("filter_reasons", {}).items()
                    if isinstance(
                        data.get("filter_reasons"),
                        Mapping,
                    )
                    else ()
                )
                if isinstance(reason, str)
                and isinstance(count, int)
                and not isinstance(count, bool)
                and count >= 0
            },
            elapsed_seconds=optional_float(data.get("elapsed_seconds")),
            elapsed_ms=optional_float(data.get("elapsed_ms")),
            retryable=bool(data.get("retryable", False)),
            error=optional_str(data.get("error")),
            error_code=optional_str(data.get("error_code")),
        )

    @property
    def paper_count(self) -> int:
        """Backward-compatible alias used by legacy internal consumers."""
        return self.quality_retained_count

    @property
    def retained_count(self) -> int:
        """Backward-compatible alias used by legacy internal consumers."""
        return self.quality_retained_count


@dataclass
class JobRecord:
    """Persisted public job state."""

    job_id: str
    status: str
    progress: int
    current_stage: str
    topic: str
    start_year: int
    end_year: int
    sources: list[SourceProgressState]
    limit_per_source: int
    timeout_seconds: float
    force_refresh: bool
    include_references: bool
    is_demo: bool
    created_at: str
    include_low_quality: bool = False
    parent_job_id: str | None = None
    retry_sources: list[str] = field(default_factory=list)
    started_at: str | None = None
    finished_at: str | None = None
    duration_seconds: float | None = None
    errors: list[dict[str, str]] = field(default_factory=list)
    reports: dict[str, Path] = field(default_factory=dict)
    result_file: str | None = None

    @property
    def is_terminal(self) -> bool:
        return self.status in TERMINAL_STATUSES

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "progress": self.progress,
            "current_stage": self.current_stage,
            "topic": self.topic,
            "start_year": self.start_year,
            "end_year": self.end_year,
            "sources": [source.to_dict() for source in self.sources],
            "limit_per_source": self.limit_per_source,
            "timeout_seconds": self.timeout_seconds,
            "force_refresh": self.force_refresh,
            "include_references": self.include_references,
            "include_low_quality": self.include_low_quality,
            "parent_job_id": self.parent_job_id,
            "retry_sources": list(self.retry_sources),
            "is_demo": self.is_demo,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_seconds": self.duration_seconds,
            "errors": list(self.errors),
            "reports": {
                format_name: str(path)
                for format_name, path in sorted(self.reports.items())
            },
            "result_file": self.result_file,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "JobRecord":
        return cls(
            job_id=str(data["job_id"]),
            status=str(data["status"]),
            progress=int(data.get("progress", 0)),
            current_stage=str(data.get("current_stage", "queued")),
            topic=str(data.get("topic", "")),
            start_year=int(data.get("start_year", 1)),
            end_year=int(data.get("end_year", 1)),
            sources=[
                SourceProgressState.from_dict(item)
                for item in data.get("sources", [])
                if isinstance(item, dict)
            ],
            limit_per_source=int(data.get("limit_per_source", 20)),
            timeout_seconds=float(
                data.get("timeout_seconds", DEFAULT_JOB_TIMEOUT_SECONDS)
            ),
            force_refresh=bool(data.get("force_refresh", False)),
            include_references=bool(
                data.get("include_references", True)
            ),
            include_low_quality=bool(
                data.get("include_low_quality", False)
            ),
            parent_job_id=optional_str(data.get("parent_job_id")),
            retry_sources=[
                str(source)
                for source in data.get("retry_sources", [])
                if isinstance(source, str) and source
            ],
            is_demo=bool(data.get("is_demo", False)),
            created_at=str(data.get("created_at", utc_now())),
            started_at=optional_str(data.get("started_at")),
            finished_at=optional_str(data.get("finished_at")),
            duration_seconds=optional_float(data.get("duration_seconds")),
            errors=[
                {
                    "code": str(item.get("code", "job_error")),
                    "message": str(item.get("message", "")),
                }
                for item in data.get("errors", [])
                if isinstance(item, dict)
            ],
            reports={
                str(format_name): Path(str(path))
                for format_name, path in data.get("reports", {}).items()
                if path
            },
            result_file=optional_str(data.get("result_file")),
        )


@dataclass
class JobExecutionContext:
    """Inputs and progress callbacks supplied to a job runner."""

    job_id: str
    topic: str
    start_year: int
    end_year: int
    sources: list[str]
    limit_per_source: int
    timeout_seconds: float
    force_refresh: bool
    include_references: bool
    include_low_quality: bool
    is_demo: bool
    report_dir: Path
    _manager: "JobManager" = field(repr=False)
    _deadline: float = field(repr=False)
    parent_job_id: str | None = None
    retry_sources: list[str] = field(default_factory=list)
    retry_snapshot: dict[str, Any] | None = field(
        default=None,
        repr=False,
    )

    def stage(self, name: str, progress: int) -> None:
        self._manager._update_stage(self.job_id, name, progress)

    def source_started(self, source: str) -> None:
        self._manager._source_started(self.job_id, source)

    def source_finished(
        self,
        source: str,
        status: str,
        fetched_count: int,
        quality_retained_count: int,
        error: str | None = None,
        error_code: str | None = None,
        elapsed_ms: float | None = None,
        retryable: bool = False,
        filtered_count: int = 0,
        filter_reasons: dict[str, int] | None = None,
    ) -> None:
        self._manager._source_finished(
            self.job_id,
            source,
            status,
            fetched_count,
            quality_retained_count,
            error,
            error_code,
            elapsed_ms,
            retryable,
            filtered_count,
            filter_reasons,
        )

    @property
    def remaining_seconds(self) -> float:
        return max(0.0, self._deadline - time.monotonic())

    @property
    def deadline_monotonic(self) -> float:
        return self._deadline

    def cancel_requested(self) -> bool:
        return self._manager._cancellation_requested(self.job_id)

    def checkpoint(self) -> None:
        if self.remaining_seconds <= 0:
            raise JobTimedOutError("任务超过总超时预算")
        if self.cancel_requested():
            raise JobCancelledError("任务已取消")

    def check_cancelled(self) -> None:
        """Keep local finalization responsive without reopening the fetch budget."""
        if self.cancel_requested():
            raise JobCancelledError("任务已取消")


def find_source(record: JobRecord, source_name: str) -> SourceProgressState:
    for source in record.sources:
        if source.source == source_name:
            return source
    raise ValidationError(f"unknown source in job record: {source_name}")


def finish_source(
    source: SourceProgressState,
    status: str | None = None,
    fetched_count: int | None = None,
    quality_retained_count: int | None = None,
    error: str | None = None,
    error_code: str | None = None,
    elapsed_ms: float | None = None,
    retryable: bool = False,
    filtered_count: int = 0,
    filter_reasons: dict[str, int] | None = None,
) -> None:
    if status is not None:
        source.status = status
    if error is not None:
        source.error = error
    if error_code is not None:
        source.error_code = error_code
    if fetched_count is not None:
        source.fetched_count = max(0, int(fetched_count))
    if quality_retained_count is not None:
        source.quality_retained_count = max(
            0,
            int(quality_retained_count),
        )
    if filtered_count is not None:
        source.filtered_count = max(0, int(filtered_count))
    if filter_reasons is not None:
        source.filter_reasons = {
            str(reason): max(0, int(count))
            for reason, count in filter_reasons.items()
            if isinstance(reason, str)
            and isinstance(count, int)
            and not isinstance(count, bool)
        }
    if elapsed_ms is not None:
        source.elapsed_ms = max(0.0, float(elapsed_ms))
        source.elapsed_seconds = source.elapsed_ms / 1000
        source.retryable = bool(retryable)
    if source._started_monotonic is not None:
        source.elapsed_seconds = max(
            0.0,
            time.monotonic() - source._started_monotonic,
        )
        if source.elapsed_ms is None:
            source.elapsed_ms = source.elapsed_seconds * 1000
    elif source.elapsed_seconds is None:
        source.elapsed_seconds = (
            (source.elapsed_ms or 0.0) / 1000
        )


def finish_record(record: JobRecord) -> None:
    if record.finished_at is None:
        record.finished_at = utc_now()
    if record.duration_seconds is None and record.started_at:
        try:
            started = datetime.fromisoformat(
                record.started_at.replace("Z", "+00:00")
            )
            finished = datetime.fromisoformat(
                record.finished_at.replace("Z", "+00:00")
            )
            record.duration_seconds = max(
                0.0,
                (finished - started).total_seconds(),
            )
        except ValueError:
            record.duration_seconds = 0.0


def classify_exception(
    exc: Exception,
    secret: str | None = None,
) -> tuple[str, str]:
    message = safe_exception_message(exc, secret)
    if isinstance(exc, RateLimitError):
        return RATE_LIMITED_CODE, RATE_LIMITED_MESSAGE
    if is_restricted_network_error(message):
        return RESTRICTED_NETWORK_CODE, RESTRICTED_NETWORK_MESSAGE
    return "job_failed", message


def error_code_for_message(message: str | None) -> str | None:
    if message:
        if is_restricted_network_error(message):
            return RESTRICTED_NETWORK_CODE
        if "rate limit" in message.casefold():
            return RATE_LIMITED_CODE
    return None


def is_restricted_network_error(message: str) -> bool:
    normalized = message.casefold()
    return any(marker in normalized for marker in _RESTRICTED_NETWORK_MARKERS)


def safe_exception_message(
    exc: Exception,
    secret: str | None = None,
) -> str:
    message = str(exc).strip() or exc.__class__.__name__
    sensitive_values = {
        value.strip()
        for value in (
            secret,
            os.environ.get("OPENALEX_MAILTO"),
        )
        if isinstance(value, str) and value.strip()
    }
    for value in sorted(sensitive_values, key=len, reverse=True):
        message = message.replace(value, "[已隐藏]")
    return message


def validate_timeout(value: Any) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or float(value) <= 0
    ):
        raise ValidationError("timeout_seconds 必须是正数")
    return float(value)


def optional_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value)
    return text if text else None


def utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )
