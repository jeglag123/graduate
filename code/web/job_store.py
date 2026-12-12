"""Atomic persistence for background job records and results."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from datetime import datetime, timezone
from typing import Any, Iterator

from web.job_models import TERMINAL_STATUSES, JobNotFoundError, JobRecord


JOB_ID_PATTERN = re.compile(r"^[a-f0-9]{32}$")
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "jobs"


class JobStore:
    """Read and write job artifacts below one data directory."""

    def __init__(self, data_dir: Path | str | None = None) -> None:
        self.data_dir = Path(
            DEFAULT_DATA_DIR if data_dir is None else data_dir
        ).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def load_record(self, job_id: str) -> JobRecord:
        path = self._record_path(job_id)
        if not path.exists():
            raise JobNotFoundError("任务不存在")
        try:
            return JobRecord.from_dict(_read_json(path))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise JobNotFoundError("任务记录无法读取") from exc

    def save_record(self, record: JobRecord) -> None:
        _write_json_atomic(
            self.data_dir / f"{record.job_id}.json",
            record.to_dict(),
        )

    def write_result(self, job_id: str, payload: dict[str, Any]) -> Path:
        path = self.result_path(job_id)
        _write_json_atomic(path, payload)
        return path

    def read_result(self, record: JobRecord) -> dict[str, Any] | None:
        if not record.result_file:
            return None
        path = Path(record.result_file)
        if not path.exists():
            return None
        return _read_json(path)

    def write_retry_snapshot(
        self,
        job_id: str,
        payload: dict[str, Any],
    ) -> Path:
        path = self.retry_snapshot_path(job_id)
        _write_json_atomic(path, payload)
        return path

    def read_retry_snapshot(
        self,
        job_id: str,
    ) -> dict[str, Any] | None:
        path = self.retry_snapshot_path(job_id)
        if not path.exists():
            return None
        try:
            payload = _read_json(path)
        except (OSError, ValueError, TypeError):
            return None
        return payload if isinstance(payload, dict) else None

    def report_dir(self, job_id: str) -> Path:
        return self.data_dir / job_id / "reports"

    def record_path(self, job_id: str) -> Path:
        return self._record_path(job_id)

    def result_path(self, job_id: str) -> Path:
        if (
            not isinstance(job_id, str)
            or not JOB_ID_PATTERN.fullmatch(job_id)
        ):
            raise JobNotFoundError("任务不存在")
        return self.data_dir / f"{job_id}.result.json"

    def retry_snapshot_path(self, job_id: str) -> Path:
        if (
            not isinstance(job_id, str)
            or not JOB_ID_PATTERN.fullmatch(job_id)
        ):
            raise JobNotFoundError("任务不存在")
        return self.data_dir / job_id / "retry-snapshot.json"

    def iter_records(self) -> Iterator[JobRecord]:
        for path in self.data_dir.glob("*.json"):
            if path.name.endswith(".result.json"):
                continue
            try:
                yield JobRecord.from_dict(_read_json(path))
            except (OSError, ValueError, KeyError, TypeError):
                continue

    def cleanup_orphaned_results(self) -> list[Path]:
        """Delete result files that no completed task record can reference."""
        records = {record.job_id: record for record in self.iter_records()}
        removed: list[Path] = []
        for path in sorted(self.data_dir.glob("*.result.json")):
            job_id = path.name.removesuffix(".result.json")
            record = records.get(job_id)
            referenced = (
                record is not None
                and record.status in {"completed", "partial"}
                and bool(record.result_file)
                and Path(record.result_file).resolve() == path.resolve()
            )
            if referenced:
                continue
            path.unlink(missing_ok=True)
            removed.append(path)
        return removed

    def cleanup_retention(
        self,
        *,
        retention_days: float | None,
        max_records: int,
    ) -> list[str]:
        """Prune expired terminal tasks and cap retained terminal records."""
        records: list[tuple[JobRecord, Path]] = []
        for path in self.data_dir.glob("*.json"):
            if path.name.endswith(".result.json"):
                continue
            try:
                record = JobRecord.from_dict(_read_json(path))
            except (OSError, ValueError, KeyError, TypeError):
                continue
            if record.status not in TERMINAL_STATUSES:
                continue
            records.append((record, path))

        now = datetime.now(timezone.utc)
        remove_ids: set[str] = set()
        if retention_days is not None:
            for record, _path in records:
                created_at = _parse_datetime(record.created_at)
                if created_at is None:
                    continue
                age_days = max(
                    0.0,
                    (now - created_at).total_seconds() / 86400,
                )
                if age_days > retention_days:
                    remove_ids.add(record.job_id)

        retained = [
            (record, path)
            for record, path in records
            if record.job_id not in remove_ids
        ]
        retained.sort(
            key=lambda item: (
                _parse_datetime(item[0].created_at)
                or datetime.min.replace(tzinfo=timezone.utc),
                item[0].job_id,
            ),
            reverse=True,
        )
        for record, _path in retained[max(0, int(max_records)) :]:
            remove_ids.add(record.job_id)

        for job_id in sorted(remove_ids):
            self._delete_job_artifacts(job_id)
        return sorted(remove_ids)

    def _delete_job_artifacts(self, job_id: str) -> None:
        try:
            record_path = self.record_path(job_id)
        except JobNotFoundError:
            return
        record_path.unlink(missing_ok=True)
        self.result_path(job_id).unlink(missing_ok=True)
        job_dir = self.data_dir / job_id
        if job_dir.is_dir():
            shutil.rmtree(job_dir)

    def _record_path(self, job_id: str) -> Path:
        if (
            not isinstance(job_id, str)
            or not JOB_ID_PATTERN.fullmatch(job_id)
        ):
            raise JobNotFoundError("任务不存在")
        return self.data_dir / f"{job_id}.json"


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _parse_datetime(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _write_json_atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(
        payload,
        ensure_ascii=False,
        indent=2,
    )
    descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(serialized)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise
