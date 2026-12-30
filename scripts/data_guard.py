"""Fail when tracked or staged files look like licensed GRID data."""

import re
import subprocess
import sys

FORBIDDEN = re.compile(
    r"\.(zst|jsonl|parquet|sqlite|duckdb)$|stl-hackathon-2026-grid-starter", re.I
)


def find_violations(paths: list[str]) -> list[str]:
    return [p for p in paths if FORBIDDEN.search(p)]


def _git_lines(*args: str) -> list[str]:
    out = subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if line]


def main() -> int:
    paths = _git_lines("ls-files") + _git_lines("diff", "--cached", "--name-only")
    bad = sorted(set(find_violations(paths)))
    if bad:
        print("Data guard: refusing, these paths look like licensed data:", file=sys.stderr)
        for p in bad:
            print(f"  {p}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
