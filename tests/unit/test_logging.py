from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from apt_ids.util.logging import configure_logging, get_logger


@pytest.fixture(autouse=True)
def _restore_root() -> Iterator[None]:
    root = logging.getLogger()
    saved, level = list(root.handlers), root.level
    yield
    for handler in list(root.handlers):
        if handler not in saved:
            root.removeHandler(handler)
            handler.close()
    root.setLevel(level)


def test_idempotent(tmp_path: Path) -> None:
    root = logging.getLogger()
    configure_logging(log_file=tmp_path / "a.log")
    first = len(root.handlers)
    configure_logging(log_file=tmp_path / "a.log")
    assert len(root.handlers) == first


def test_reconfigure_replaces_file_handler(tmp_path: Path) -> None:
    root = logging.getLogger()
    configure_logging(log_file=tmp_path / "a.log")
    with_file = len(root.handlers)
    configure_logging()
    assert len(root.handlers) == with_file - 1


def test_file_handler_writes(tmp_path: Path) -> None:
    log = tmp_path / "sub" / "run.log"
    configure_logging(level="DEBUG", log_file=log)
    get_logger("apt_ids.test").info("hello-file")
    for handler in logging.getLogger().handlers:
        handler.flush()
    assert "hello-file" in log.read_text(encoding="utf-8")


def test_output_goes_to_stderr_not_print(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging()
    get_logger("apt_ids.test").warning("via-logging")
    out = capsys.readouterr()
    assert out.out == ""


def test_bad_level_rejected() -> None:
    with pytest.raises(ValueError, match="level"):
        configure_logging(level="LOUD")


def test_no_print_calls_in_src() -> None:
    import ast

    src = Path(__file__).resolve().parents[2] / "src"
    for path in src.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "print":
                pytest.fail(f"print() call in {path}:{node.lineno}")
