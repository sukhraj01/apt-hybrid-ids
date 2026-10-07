PYTHON ?= python3
VENV   ?= .venv
BIN    := $(VENV)/bin

.PHONY: setup test lint check-docs

setup:
	@$(PYTHON) -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else "apt-ids needs Python >= 3.11; got " + sys.version.split()[0] + " from PYTHON=$(PYTHON)")'
	@test -x $(BIN)/python || $(PYTHON) -m venv $(VENV)
	$(BIN)/python -m pip install --upgrade pip
	$(BIN)/python -m pip install -c constraints.txt -e ".[dev,dl]"

test:
	$(BIN)/pytest

lint:
	$(BIN)/ruff check src tests scripts docs/evidence
	$(BIN)/ruff format --check src tests scripts
	$(BIN)/mypy

check-docs:
	$(BIN)/python scripts/build_docs.py --check
	$(BIN)/python scripts/check_docs.py
