"""Shared absolute-deadline checks for academic API adapters."""

from __future__ import annotations

import math
import time
from collections.abc import Callable

from src.utils.errors import (
    DeadlineExceededError,
    OperationCancelledError,
    ValidationError,
)


def validate_operation_guard(
    deadline: float | None,
    stop_requested: Callable[[], bool] | None,
) -> None:
    if deadline is not None:
        if (
            isinstance(deadline, bool)
            or not isinstance(deadline, (int, float))
            or not math.isfinite(float(deadline))
        ):
            raise ValidationError(
                "deadline must be a finite monotonic timestamp or None"
            )
    if stop_requested is not None and not callable(stop_requested):
        raise ValidationError("stop_requested must be callable or None")


def check_operation_guard(
    deadline: float | None,
    stop_requested: Callable[[], bool] | None,
    *,
    clock: Callable[[], float] = time.monotonic,
) -> None:
    if deadline is not None and clock() >= deadline:
        raise DeadlineExceededError(
            "operation exceeded its absolute deadline"
        )
    if stop_requested is not None and stop_requested():
        raise OperationCancelledError("operation was cancelled")


def bounded_timeout(
    timeout: float,
    deadline: float | None,
    *,
    clock: Callable[[], float] = time.monotonic,
) -> float:
    if deadline is None:
        return timeout
    remaining = deadline - clock()
    if remaining <= 0:
        raise DeadlineExceededError(
            "operation exceeded its absolute deadline"
        )
    return max(0.001, min(timeout, remaining))


def sleep_before_retry(
    delay: float,
    deadline: float | None,
    stop_requested: Callable[[], bool] | None,
    sleep: Callable[[float], None],
    *,
    clock: Callable[[], float] = time.monotonic,
) -> None:
    check_operation_guard(
        deadline,
        stop_requested,
        clock=clock,
    )
    if deadline is not None and clock() + delay >= deadline:
        raise DeadlineExceededError(
            "retry backoff would exceed the absolute deadline"
        )
    sleep(delay)
    check_operation_guard(
        deadline,
        stop_requested,
        clock=clock,
    )
