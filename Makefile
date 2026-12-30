.PHONY: check lint test guard web-check e2e data-test dev-api dev-web

check: guard lint test web-check

guard:
	uv run python scripts/data_guard.py

lint:
	uv run ruff check .
	uv run ruff format --check .

test:
	uv run pytest

web-check:
	cd web && npm run check && npm run build

e2e:
	cd web && npm run e2e

data-test:
	uv run pytest -m data

dev-api:
	uv run python -m tripwire.api

dev-web:
	cd web && npm run dev
