"""FastAPI application for the Research Atlas web workspace."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from src.apis.openalex import openalex_capabilities
from src.models import SUPPORTED_SOURCES
from web.jobs import (
    JobManager,
    JobNotFoundError,
    JobRetryConflictError,
    JobResultUnavailableError,
)
from web.schemas import (
    CapabilitiesResponse,
    HealthResponse,
    JobResponse,
    ResultResponse,
    SearchRequest,
)
from web.serializers import serialize_job


API_VERSION = "batch-32"
STATIC_DIR = Path(__file__).resolve().parent / "static" / "dist"
STATIC_ASSET_SUFFIXES = frozenset(
    {
        ".css",
        ".gif",
        ".ico",
        ".jpeg",
        ".jpg",
        ".js",
        ".json",
        ".map",
        ".mjs",
        ".otf",
        ".png",
        ".svg",
        ".ttf",
        ".txt",
        ".wasm",
        ".webp",
        ".woff",
        ".woff2",
    }
)


def create_app(
    *,
    job_manager: JobManager | None = None,
    static_dir: Path | str | None = None,
    api_version: str = API_VERSION,
    runtime_role: Literal["production", "acceptance"] = "production",
) -> FastAPI:
    """Create an app with injectable jobs and static assets for tests."""
    if runtime_role not in {"production", "acceptance"}:
        raise ValueError("runtime_role must be production or acceptance")

    @asynccontextmanager
    async def lifespan(active_app: FastAPI):
        active_app.state.job_manager.start()
        try:
            yield
        finally:
            active_app.state.job_manager.shutdown(wait=False)

    app = FastAPI(
        title="文脉 Research Atlas API",
        version=api_version,
        description="多源学术文献趋势分析与选题辅助 API",
        lifespan=lifespan,
    )
    app.state.job_manager = job_manager or JobManager()
    app.state.static_dir = Path(STATIC_DIR if static_dir is None else static_dir)
    app.state.api_version = api_version
    app.state.runtime_role = runtime_role
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "detail": {
                    "code": "validation_error",
                    "message": "请求参数校验失败，请检查以下字段",
                    "errors": _validation_errors(exc),
                }
            },
        )

    @app.get("/api/health", response_model=HealthResponse)
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "wenmai-api",
            "version": app.state.api_version,
            "runtime": app.state.runtime_role,
        }

    @app.get(
        "/api/capabilities",
        response_model=CapabilitiesResponse,
    )
    async def capabilities() -> dict[str, Any]:
        runner = app.state.job_manager.runner
        sources = getattr(runner, "source_names", [])
        registered_sources = (
            [str(source) for source in sources]
            if isinstance(sources, (list, tuple))
            else []
        )
        return {
            **openalex_capabilities(),
            "sources": registered_sources,
            "source_capabilities": {
                source: source in registered_sources
                for source in SUPPORTED_SOURCES
            },
        }

    @app.post(
        "/api/search",
        response_model=JobResponse,
        status_code=202,
    )
    async def search(request: SearchRequest) -> dict[str, Any]:
        return serialize_job(app.state.job_manager.create_search(request))

    @app.post(
        "/api/demo",
        response_model=JobResponse,
        status_code=202,
    )
    async def demo() -> dict[str, Any]:
        return serialize_job(app.state.job_manager.create_demo())

    @app.get(
        "/api/jobs/{job_id}",
        response_model=JobResponse,
    )
    async def get_job(job_id: str) -> dict[str, Any]:
        try:
            return serialize_job(app.state.job_manager.get_job(job_id))
        except JobNotFoundError as exc:
            raise _not_found(str(exc)) from exc

    @app.post(
        "/api/jobs/{job_id}/cancel",
        response_model=JobResponse,
    )
    async def cancel_job(job_id: str) -> dict[str, Any]:
        try:
            return serialize_job(app.state.job_manager.cancel(job_id))
        except JobNotFoundError as exc:
            raise _not_found(str(exc)) from exc

    @app.post(
        "/api/jobs/{job_id}/retry-failed",
        response_model=JobResponse,
        status_code=202,
    )
    async def retry_failed_sources(job_id: str) -> dict[str, Any]:
        try:
            record = app.state.job_manager.retry_failed(job_id)
        except JobNotFoundError as exc:
            raise _not_found(str(exc)) from exc
        except JobRetryConflictError as exc:
            raise _conflict(exc.code, str(exc)) from exc
        return serialize_job(record)

    @app.get(
        "/api/jobs/{job_id}/result",
        response_model=ResultResponse,
    )
    async def get_result(job_id: str) -> dict[str, Any]:
        try:
            job = app.state.job_manager.get_job(job_id)
        except JobNotFoundError as exc:
            raise _not_found(str(exc)) from exc
        result = app.state.job_manager.get_result(job_id)
        if result is None:
            message = (
                "任务未成功完成，无法读取结果"
                if job.status in {"failed", "cancelled", "timed_out"}
                else "任务尚未完成，结果尚未生成"
            )
            raise _conflict(
                "result_unavailable",
                message,
            )
        return result

    @app.get("/api/jobs/{job_id}/report")
    async def get_report(job_id: str, format: str = "md") -> FileResponse:
        normalized = format.strip().casefold()
        if normalized not in {"md", "csv"}:
            raise _validation_error(
                "format",
                "报告格式仅支持 md 或 csv",
            )
        try:
            path = app.state.job_manager.get_report(job_id, normalized)
        except JobNotFoundError as exc:
            raise _not_found(str(exc)) from exc
        except JobResultUnavailableError as exc:
            raise _conflict("report_unavailable", str(exc)) from exc
        media_type = "text/markdown" if normalized == "md" else "text/csv"
        return FileResponse(
            path,
            media_type=media_type,
            filename=path.name,
        )

    @app.get("/api/{path:path}")
    async def unknown_api(path: str) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={
                "detail": {
                    "code": "not_found",
                    "message": f"API 路径不存在：/api/{path}",
                }
            },
        )

    @app.get(
        "/{full_path:path}",
        include_in_schema=False,
        response_model=None,
    )
    async def spa_fallback(full_path: str) -> FileResponse | JSONResponse:
        if full_path.startswith("api/") or full_path == "api":
            return JSONResponse(
                status_code=404,
                content={
                    "detail": {
                        "code": "not_found",
                        "message": "API 路径不存在",
                    }
                },
            )
        static_dir = app.state.static_dir
        candidate = _safe_static_file(static_dir, full_path)
        if candidate is not None and candidate.is_file():
            return FileResponse(candidate)
        if _is_static_asset_request(full_path):
            return JSONResponse(
                status_code=404,
                content={
                    "detail": {
                        "code": "asset_not_found",
                        "message": f"静态资源不存在：/{full_path}",
                    }
                },
            )
        index = static_dir / "index.html"
        if index.is_file():
            return FileResponse(index)
        return JSONResponse(
            status_code=404,
            content={
                "detail": {
                    "code": "frontend_not_built",
                    "message": "React 静态目录尚未构建",
                }
            },
        )

    return app


def _is_static_asset_request(full_path: str) -> bool:
    normalized = full_path.replace("\\", "/").casefold()
    return (
        normalized.startswith("assets/")
        or PurePosixPath(normalized).suffix in STATIC_ASSET_SUFFIXES
    )


def _validation_errors(exc: RequestValidationError) -> list[dict[str, str]]:
    errors: list[dict[str, str]] = []
    for item in exc.errors():
        location = [
            str(part)
            for part in item.get("loc", ())
            if part not in {"body", "query", "path"}
        ]
        field = ".".join(location) or "request"
        message = _translate_validation_message(item, field)
        errors.append(
            {
                "field": field,
                "message": message,
            }
        )
    return errors


def _translate_validation_message(
    item: dict[str, Any],
    field: str,
) -> str:
    error_type = str(item.get("type", ""))
    if error_type == "missing":
        return "字段不能为空"
    if error_type == "list_type":
        return "必须是列表"
    if error_type in {"int_type", "int_parsing", "int_from_float"}:
        return "必须是整数"
    if error_type in {
        "float_type",
        "float_parsing",
        "finite_number",
    }:
        return "必须是数字"
    if error_type in {"bool_type", "bool_parsing"}:
        return "必须是布尔值"
    if error_type in {"string_type", "string_unicode"}:
        return "必须是字符串"
    if error_type in {"json_invalid", "json_type"}:
        return "请求体必须是有效的 JSON"
    if error_type == "model_attributes_type":
        return "请求体必须是 JSON 对象"
    if error_type == "extra_forbidden":
        return "不允许该字段"
    if error_type in {"too_short", "string_too_short"}:
        if field == "topic":
            return "研究主题不能为空"
        if field == "sources":
            return "至少选择一个数据来源"
        return "内容长度不足"
    if error_type in {"too_long", "string_too_long"}:
        return "内容长度超出限制"

    message = str(item.get("msg", "参数无效"))
    if message.startswith("Value error, "):
        return message[len("Value error, ") :]
    return message


def _not_found(message: str) -> HTTPException:
    return HTTPException(
        status_code=404,
        detail={
            "code": "job_not_found",
            "message": message,
        },
    )


def _conflict(code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=409,
        detail={
            "code": code,
            "message": message,
        },
    )


def _validation_error(field: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={
            "code": "validation_error",
            "message": "请求参数校验失败，请检查以下字段",
            "errors": [{"field": field, "message": message}],
        },
    )


def _safe_static_file(root: Path, relative: str) -> Path | None:
    if not relative or relative.endswith("/"):
        return None
    try:
        root_resolved = root.resolve()
        candidate = (root / relative).resolve()
        candidate.relative_to(root_resolved)
    except (OSError, ValueError):
        return None
    return candidate


app = create_app()
