import argparse
from collections import Counter
from pathlib import Path

from tripwire.config import data_dir
from tripwire.etl.db import connect, read_patches, write_series
from tripwire.etl.parser import parse_series
from tripwire.etl.series_index import team_series
from tripwire.metrics.zone_build import build_zones

DEFAULT_DB = Path("cache/tripwire.duckdb")


def _selected(teams: list[str]):
    return [s for team in teams for s in team_series(team)]


def cmd_list(args: argparse.Namespace) -> None:
    series = _selected(args.team)
    for event, n in sorted(Counter(s.event for s in series).items()):
        print(f"{n:3d}  {event}")
    print(f"{len(series)} series")


def cmd_load(args: argparse.Namespace) -> None:
    con = connect(args.db)
    patches = read_patches(data_dir())
    series = _selected(args.team)
    for i, s in enumerate(series, start=1):
        write_series(con, s, parse_series(s.series_id, s.feed), patches)
        print(f"[{i}/{len(series)}] {s.series_id} {s.event}", flush=True)
    build_zones(con)


def main() -> None:
    parser = argparse.ArgumentParser(prog="tripwire.etl")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("list", cmd_list), ("load", cmd_load)):
        p = sub.add_parser(name)
        p.add_argument("--team", action="append", default=None)
        p.set_defaults(func=fn)
        if name == "load":
            p.add_argument("--db", type=Path, default=DEFAULT_DB)
    args = parser.parse_args()
    args.team = args.team or ["Cloud9", "Cloud9 GC"]
    args.func(args)


if __name__ == "__main__":
    main()
