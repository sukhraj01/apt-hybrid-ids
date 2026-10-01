"""The one logging entry point. No ``print`` anywhere in ``src/`` (CLAUDE.md §7).

This is the only module allowed to configure the root logger.
"""

from __future__ import annotations

import logging as _logging
from pathlib import Path

_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
_MANAGED = "_apt_ids_managed"


def configure_logging(level: str = "INFO", log_file: Path | None = None) -> None:
    """Configure the root logger. Idempotent: our handlers are replaced, never duplicated."""
    numeric = _logging.getLevelName(level.upper())
    if not isinstance(numeric, int):
        raise ValueError(f"unknown log level: {level!r}")

    root = _logging.getLogger()
    for handler in [h for h in root.handlers if getattr(h, _MANAGED, False)]:
        root.removeHandler(handler)
        handler.close()

    handlers: list[_logging.Handler] = [_logging.StreamHandler()]
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(_logging.FileHandler(log_file, encoding="utf-8"))
    formatter = _logging.Formatter(_FORMAT)
    for handler in handlers:
        handler.setFormatter(formatter)
        setattr(handler, _MANAGED, True)
        root.addHandler(handler)
    root.setLevel(numeric)


def get_logger(name: str) -> _logging.Logger:
    """Return a named logger (pass ``__name__``)."""
    return _logging.getLogger(name)
