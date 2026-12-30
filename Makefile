.PHONY: check lint test guard data-test

check: guard lint test

guard:
	uv run python scripts/data_guard.py

lint:
	uv run ruff check .
	uv run ruff format --check .

test:
	uv run pytest

data-test:
	uv run pytest -m data
