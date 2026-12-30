import argparse
from collections import Counter

from tripwire.etl.series_index import team_series


def main() -> None:
    parser = argparse.ArgumentParser(prog="tripwire.etl")
    parser.add_argument("team", nargs="?", default="Cloud9")
    args = parser.parse_args()
    series = team_series(args.team)
    per_event = Counter(s.event for s in series)
    print(f"{args.team}: {len(series)} series")
    for event, n in sorted(per_event.items()):
        print(f"  {n:3d}  {event}")


if __name__ == "__main__":
    main()
