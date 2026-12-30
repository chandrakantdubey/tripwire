import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from tripwire.config import data_dir
from tripwire.etl.coverage import markdown
from tripwire.etl.db import connect, read_patches, write_series
from tripwire.etl.load import load_series
from tripwire.etl.series_index import Series, read_series
from tripwire.metrics.zone_build import build_zones

DEFAULT_DB = Path("cache/tripwire.duckdb")
DEFAULT_TEAMS = ("Cloud9", "Cloud9 GC")


def select(teams: list[str], events: list[str]) -> list[Series]:
    def wanted(s: Series) -> bool:
        return any(t in s.teams for t in teams) or any(e in s.event for e in events)

    return [s for s in read_series() if wanted(s)]


def cmd_list(args: argparse.Namespace) -> None:
    series = select(args.team, args.event)
    for event, n in sorted(Counter(s.event for s in series).items()):
        print(f"{n:3d}  {event}")
    print(f"{len(series)} series")


def cmd_load(args: argparse.Namespace) -> None:
    con = connect(args.db)
    patches = read_patches(data_dir())
    series = select(args.team, args.event)
    done = {r[0] for r in con.execute("SELECT series_id FROM series").fetchall()}
    todo = [s for s in series if args.force or s.series_id not in done]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, (s, parsed) in enumerate(
            zip(todo, pool.map(load_series, todo), strict=True), start=1
        ):
            write_series(con, s, parsed, patches)
            print(f"[{i}/{len(todo)}] {s.series_id} {s.event}", flush=True)
    build_zones(con)
    print(f"{len(series) - len(todo)} series already loaded, {len(todo)} loaded now")


def cmd_zones(args: argparse.Namespace) -> None:
    con = connect(args.db)
    build_zones(con)
    print(con.execute("SELECT count(*) FROM zones").fetchone()[0], "zones")


def cmd_coverage(args: argparse.Namespace) -> None:
    print(markdown(connect(args.db)))


def main() -> None:
    parser = argparse.ArgumentParser(prog="tripwire.etl")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("list", cmd_list), ("load", cmd_load)):
        p = sub.add_parser(name)
        p.add_argument("--team", action="append", default=[])
        p.add_argument("--event", action="append", default=[])
        p.set_defaults(func=fn)
        if name == "load":
            p.add_argument("--db", type=Path, default=DEFAULT_DB)
            p.add_argument("--workers", type=int, default=3)
            p.add_argument("--force", action="store_true")
    for name, fn in (("zones", cmd_zones), ("coverage", cmd_coverage)):
        extra = sub.add_parser(name)
        extra.add_argument("--db", type=Path, default=DEFAULT_DB)
        extra.set_defaults(func=fn)
    args = parser.parse_args()
    if args.command in ("list", "load") and not args.team and not args.event:
        args.team = list(DEFAULT_TEAMS)
    args.func(args)


if __name__ == "__main__":
    main()
