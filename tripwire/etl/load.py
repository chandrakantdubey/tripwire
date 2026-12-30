from tripwire.catalog import Catalog
from tripwire.etl.casts import build_casts, read_supplement
from tripwire.etl.parser import ParsedSeries, parse_series
from tripwire.etl.series_index import Series


def load_series(series: Series, catalog: Catalog | None = None) -> ParsedSeries:
    parsed = parse_series(series.series_id, series.feed)
    if series.supplement is not None and parsed.games:
        games = {g.game_id: g for g in parsed.games}
        parsed.casts, parsed.low_rate = build_casts(
            read_supplement(series.supplement), games, catalog or Catalog.load()
        )
    return parsed
