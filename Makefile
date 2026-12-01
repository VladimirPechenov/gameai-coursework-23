# Ручные команды для Windows приведены в README.
.DEFAULT_GOAL := help
PYTHON ?= python

.PHONY: help install precommit run lint format test check

install:
	$(PYTHON) -m pip install -r requirements.txt

precommit:
	pre-commit install

run:
	$(PYTHON) experiments/run_baseline.py

lint:
	ruff check .
	ruff format --check .

format:
	ruff check --fix .
	ruff format .

test:
	$(PYTHON) -m pytest

check: lint test

help:
	@echo "make install | run | check | format | precommit"
