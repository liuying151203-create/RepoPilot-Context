.PHONY: build format lint test

build:
	uv sync --all-groups
	uv run pre-commit install

format:
	uv run ruff check --fix .
	uv run ruff format .

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run pyright

test:
	uv run pytest

