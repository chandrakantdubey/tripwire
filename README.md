# Tripwire

Opponent scouting for VALORANT. Pick an opponent and a map, and get the few habits Cloud9 can exploit, each with the rounds behind it and a suggested response.

- **Matchup Brief:** up to five insight cards, each with round counts, a confidence label and an evidence link.
- **Utility Map:** a heatmap of where an opponent casts an ability category, filtered by side, agent and time window, with a ranked list of positions.
- **Operator Profile:** Operator buy rate by round type, holders, hand-offs, and aggression by time window.
- **Self-Scout:** a predictability score for Cloud9 and its three most predictable habits.
- **Evidence drawer:** the rounds behind every number. Raw events never reach the browser.
- **Export:** print the brief as a single A4 page or download a PNG.

Every statement shows how many rounds, matches and events stand behind it. See [METHODOLOGY.md](METHODOLOGY.md) for definitions and limits.

## Requirements

- [uv](https://docs.astral.sh/uv/) with Python 3.13
- Node 22
- The GRID data repository cloned next to this one, never inside it

```
hackathon/
  stl-hackathon-2026-grid-starter/
  tripwire/
```

Set `STL_DATA_DIR` to the data repository. It defaults to `../stl-hackathon-2026-grid-starter`.

## Run it

```
uv sync
(cd web && npm install)
uv run python -m tripwire.etl load
make dev-api
make dev-web
```

Open http://localhost:5173. Loading the 28 Cloud9 series is the default. Add `--event "VCT Americas" --event "Masters"` to load the opponents Cloud9 faces, or `--team NAME` for one team. `load` skips series already in `cache/tripwire.duckdb`, which is gitignored. `--force` reloads them.

To try the interface without data, open http://localhost:5173/?fixtures=1 with only `make dev-web` running. Fixture mode uses hand-made data.

## Development

```
git config core.hooksPath .githooks
make check        # data guard, lint, Python tests, web lint, tests and build
make e2e          # Playwright against fixtures
make data-test    # checks against the real data, local only
```

The pre-commit hook and CI reject any staged or tracked data file. See [docs/api.md](docs/api.md), [docs/data-notes.md](docs/data-notes.md) and [TOOLING.md](TOOLING.md).

## Data notice

Match data provided by GRID. VALORANT and League of Legends are trademarks of Riot Games, Inc. Not endorsed by Riot Games. The data is licensed for this hackathon only and is never committed to this repository. The map outline is drawn from player-position density in a neutral palette and uses no Riot art.
