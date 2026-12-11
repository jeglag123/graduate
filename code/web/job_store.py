"""Atomic persistence for background job records and results."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Iterator

from web.job_models import JobNotFoundError, JobRecord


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
        path = self.data_dir / f"{job_id}.result.json"
        _write_json_atomic(path, payload)
        return path

    def read_result(self, record: JobRecord) -> dict[str, Any] | None:
        if not record.result_file:
            return None
        path = Path(record.result_file)
        if not path.exists():
            return None
        return _read_json(path)

    def report_dir(self, job_id: str) -> Path:
        return self.data_dir / job_id / "reports"

    def iter_records(self) -> Iterator[JobRecord]:
        for path in self.data_dir.glob("*.json"):
            if path.name.endswith(".result.json"):
                continue
            try:
                yield JobRecord.from_dict(_read_json(path))
            except (OSError, ValueError, KeyError, TypeError):
                continue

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
