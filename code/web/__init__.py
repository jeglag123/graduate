"""FastAPI application package for the Research Atlas web workspace."""

from __future__ import annotations

from typing import Any

__all__ = ["create_app"]


def __getattr__(name: str) -> Any:
    """Keep package imports lightweight and avoid creating a global job manager."""
    if name == "create_app":
        from .app import create_app

        return create_app
    raise AttributeError(name)
