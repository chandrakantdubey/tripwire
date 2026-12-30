# Tripwire

Opponent scouting for VALORANT. Pick an opponent and a map, and get the few habits Cloud9 can exploit, each with the rounds behind it and a suggested response.

Status: foundation. Data loading, metrics, API and web app are in progress.

## Requirements

- [uv](https://docs.astral.sh/uv/) with Python 3.13
- The GRID data repository cloned next to this one, never inside it

```
hackathon/
  stl-hackathon-2026-grid-starter/
  tripwire/
```

Set `STL_DATA_DIR` to the data repository path. It defaults to `../stl-hackathon-2026-grid-starter`.

## Development

```
uv sync
git config core.hooksPath .githooks
make check
```

`make check` runs the data guard, lint and tests. Tests that need the real data are marked `data` and run with `make data-test`.

## Data notice

Match data provided by GRID. VALORANT and League of Legends are trademarks of Riot Games, Inc. Not endorsed by Riot Games. The data is licensed for this hackathon only and is never committed to this repository.
