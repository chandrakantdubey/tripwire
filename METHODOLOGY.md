# Methodology

## Data

Input is the GRID VALORANT event feed and the ability supplement, read from `STL_DATA_DIR` and never copied into this repository. The loader streams each series once and writes a local DuckDB file that is not committed.

Rules applied while loading:

- Series and feed sessions marked `valid: false` are skipped.
- Games rolled back by `series-!started-game` are dropped, as are games that never finished.
- Records join on IDs, not names.
- Time in round is the event timestamp minus the end of freezetime.
- Casts outside a live round are dropped.
- Each game is checked against `meta/games.csv` for game ids, maps, scores and round counts (`make data-test`).

Positions in VCT Americas 2025 are sampled once per second and elsewhere about five times a second. A game is flagged low-rate when the median spacing of the movement samples around casts is above 600 ms. The UI shows a precision badge for that.

The data has no landing position for abilities. Maps show where the caster stood.

## Zones

Cast and engagement positions are binned on a 300 cm grid per map. Cells are clustered in descending order of density: the heaviest unassigned cell becomes a zone seed and takes every unassigned cell within 1,500 cm. The zone centre is the weighted mean of its cells. A point belongs to the nearest zone centre. The procedure is deterministic.

A zone has a role relative to a team's spawn. Position along the line from the team's spawn to the opposing spawn is split in thirds: home, middle, forward. Spawns are the median starting positions at live start.

## Metrics

| Metric | Definition |
|---|---|
| Utility usage in a zone | Rounds where the team cast the ability category in the zone, divided by rounds where the team had an agent with that category. At least 8 rounds are needed to state a percentage. |
| Time profile | Share of casts in 0 to 20 s, 20 to 40 s, and 40 s and later. |
| Operator buy rate | Rounds with an Operator in a player's inventory at live start, divided by rounds, by round type. |
| Holder share | Rounds a player or agent holds the Operator, divided by rounds with an Operator. |
| Hand-off rate | Among consecutive rounds that both have an Operator, rounds where the set of holders changed. |
| Aggression index | Distance from the holder's first Operator engagement to the team's spawn, divided by the distance between the two spawns, clipped to 0 to 1. |
| Confidence | High: 25 or more rounds. Medium: 10 to 24. Low: under 10. |
| Interval | Wilson 95% interval. |
| Predictability | 1 minus normalised Shannon entropy of cast counts across the zones of a map. |

Round type: rounds 1 and 13 are pistol rounds. Otherwise team loadout value at live start below 8,000 is eco, below 19,000 is force, and the rest is full.

## Operator method

Holders come from the inventory in the full state at the end of freezetime. Pickup and drop events exist only for the spike. Engagement positions come from enemy damage and kill events where the weapon is `operator`. The data has no continuous position track, so these are engagement positions.

## Insights and suggested responses

Insight sentences are filled into fixed templates, so each claim traces to counts in the data. A low-confidence insight is never shown as a headline. Suggested responses are rules in `catalog/responses.yaml`, keyed by ability category, side and zone role. Each rule has a minimum support, a plain suggestion and a caveat, and the card shows the numbers that triggered it. The data has no lineups, so suggestions are generic.

## Ability catalog

`catalog/abilities.yaml` maps each agent's abilities to a category. Two independent classification passes were compared and the 11 disagreements are listed in `docs/catalog-review.md`. Abilities missing from the catalog are `unclassified` and stay out of headline insights.

## Limits

- Landing positions are not in the data.
- VCT Americas 2025 positions are once per second.
- Suggested responses are generic.
- Some opponents have small samples, and the UI says so.
- The supplement is missing 114 `sky-smoke` casts in the Cloud9 series.
