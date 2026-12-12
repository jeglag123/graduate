"""Pydantic request and response schemas for the web API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator


SUPPORTED_SOURCES = ("crossref", "openalex", "semantic_scholar", "arxiv")


class SearchRequest(BaseModel):
    """Validated search configuration accepted by ``POST /api/search``."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
    )

    topic: str = Field(min_length=1, max_length=240)
    start_year: int
    end_year: int
    sources: list[str] = Field(min_length=1)
    limit_per_source: int = 20
    timeout_seconds: float | None = None
    force_refresh: bool = False
    include_references: bool = True
    include_low_quality: bool = False
    semantic_scholar_api_key: SecretStr | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_aliases(cls, value: Any) -> Any:
        """Accept the short S2 key spelling without exposing it downstream."""
        if not isinstance(value, dict):
            return value
        normalized = dict(value)
        if (
            "semantic_scholar_api_key" not in normalized
            and "s2_api_key" in normalized
        ):
            normalized["semantic_scholar_api_key"] = normalized.pop("s2_api_key")
        return normalized

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("研究主题不能为空")
        return cleaned

    @field_validator("start_year", "end_year")
    @classmethod
    def validate_year(cls, value: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("年份必须是整数")
        if not 1 <= value <= 9999:
            raise ValueError("年份必须在 1 到 9999 之间")
        return value

    @field_validator("sources")
    @classmethod
    def validate_sources(cls, values: list[str]) -> list[str]:
        normalized: list[str] = []
        seen: set[str] = set()
        aliases = {
            "semanticscholar": "semantic_scholar",
            "semantic scholar": "semantic_scholar",
        }
        for raw in values:
            if not isinstance(raw, str):
                raise ValueError("数据来源必须是字符串")
            source = raw.strip().casefold().replace("-", "_")
            source = aliases.get(source, source)
            if source not in SUPPORTED_SOURCES:
                raise ValueError(
                    f"不支持的数据来源：{raw}；可选值为 "
                    + "、".join(SUPPORTED_SOURCES)
                )
            if source not in seen:
                normalized.append(source)
                seen.add(source)
        if not normalized:
            raise ValueError("至少选择一个数据来源")
        return normalized

    @field_validator("limit_per_source")
    @classmethod
    def validate_limit(cls, value: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("每源返回上限必须是整数")
        if not 1 <= value <= 1000:
            raise ValueError("每源返回上限必须在 1 到 1000 之间")
        return value

    @field_validator("timeout_seconds")
    @classmethod
    def validate_timeout(cls, value: float | None) -> float | None:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("任务超时必须是数字")
        if not 0.1 <= float(value) <= 300:
            raise ValueError("任务超时必须在 0.1 到 300 秒之间")
        return float(value)

    @field_validator("force_refresh")
    @classmethod
    def validate_force_refresh(cls, value: bool) -> bool:
        if not isinstance(value, bool):
            raise ValueError("force_refresh 必须是布尔值")
        return value

    @field_validator("include_references")
    @classmethod
    def validate_include_references(cls, value: bool) -> bool:
        if not isinstance(value, bool):
            raise ValueError("include_references 必须是布尔值")
        return value

    @field_validator("include_low_quality")
    @classmethod
    def validate_include_low_quality(cls, value: bool) -> bool:
        if not isinstance(value, bool):
            raise ValueError("include_low_quality 必须是布尔值")
        return value

    @model_validator(mode="after")
    def validate_year_order(self):
        if self.start_year > self.end_year:
            raise ValueError("起始年份不能晚于结束年份")
        return self

    def public_payload(self) -> dict[str, Any]:
        """Return a persistable payload that cannot contain the API key."""
        return {
            "topic": self.topic,
            "start_year": self.start_year,
            "end_year": self.end_year,
            "sources": list(self.sources),
            "limit_per_source": self.limit_per_source,
            "timeout_seconds": self.timeout_seconds,
            "force_refresh": self.force_refresh,
            "include_references": self.include_references,
            "include_low_quality": self.include_low_quality,
        }


class SourceProgress(BaseModel):
    """Per-source state exposed to the polling client."""

    source: str
    status: Literal[
        "queued",
        "running",
        "success",
        "empty",
        "failed",
        "cancelled",
        "timed_out",
    ]
    paper_count: int = 0
    retained_count: int = 0
    filtered_count: int = 0
    filter_reasons: dict[str, int] = Field(default_factory=dict)
    elapsed_seconds: float | None = None
    elapsed_ms: float | None = None
    retryable: bool = False
    error: str | None = None
    error_code: str | None = None


class JobResponse(BaseModel):
    """Job metadata returned by the create, poll, and cancel endpoints."""

    job_id: str
    status: Literal[
        "queued",
        "running",
        "completed",
        "partial",
        "failed",
        "cancelled",
        "timed_out",
    ]
    progress: int
    current_stage: str
    topic: str
    is_demo: bool = False
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    duration_seconds: float | None = None
    timeout_seconds: float
    force_refresh: bool
    include_references: bool
    include_low_quality: bool = False
    parent_job_id: str | None = None
    retry_sources: list[str] = Field(default_factory=list)
    sources: list[SourceProgress] = Field(default_factory=list)
    errors: list[dict[str, str]] = Field(default_factory=list)
    report_formats: list[str] = Field(default_factory=list)


class ResultResponse(BaseModel):
    """Full serialized analysis result."""

    job_id: str
    status: Literal["completed", "partial"]
    is_demo: bool
    query: dict[str, Any]
    summary: dict[str, Any]
    sources: list[dict[str, Any]]
    papers: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    authors: list[dict[str, Any]]
    venues: list[dict[str, Any]]
    keywords: list[dict[str, Any]]
    trend: dict[str, Any]
    graphs: dict[str, Any]
    limits: dict[str, int]
    totals: dict[str, int]
    suggestions: list[dict[str, Any]]
    diagnostics: dict[str, Any]
    quality_report: dict[str, Any]
    generated_at: str


class HealthResponse(BaseModel):
    """Health-check payload."""

    status: Literal["ok"]
    service: str
    version: str


class CapabilitiesResponse(BaseModel):
    """Public runtime capabilities without credentials."""

    semantic_scholar_key_configured: bool
    recommended_limit: int
    anonymous_rate_limit_notice: str
