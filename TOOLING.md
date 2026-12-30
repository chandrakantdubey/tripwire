# Tooling

| Tool | Use in this repository |
|---|---|
| Kiro CLI | Wrote the ETL, metrics, API, web app and tests in a build, test and push loop. One sub-agent produced the second, independent ability classification. |
| uv, Python 3.13 | Environment and dependency management for the ETL, metrics and API |
| DuckDB | Local analytical store, queried with SQL |
| FastAPI | HTTP API returning aggregates |
| React, Vite, TypeScript | Web app with Canvas 2D heatmaps |
| Vitest, Playwright, pytest, Hypothesis | Unit, property and end-to-end tests |
| ruff, oxlint | Linting |

Checks run with `make check` locally and in GitHub Actions.

The JetBrains tools used by the author are not recorded in this repository yet. Add them here only with the commits or screenshots that show the work.
