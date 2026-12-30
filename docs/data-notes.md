# Data notes

Profile of the 28 Cloud9 series (19 "Cloud9", 9 "Cloud9 GC"), produced by `uv run python -m tripwire.etl.profile`. Counts are aggregates only. Rollback handling is not applied here, so totals can include events from abandoned games.

## Answers

| # | Question | Answer |
|---|---|---|
| U1 | Do damage and kill events carry positions and weapon? | Yes. 40,772 of 40,772 damage events and 9,844 of 9,844 kill events carry actor and target position (`state.game.position`). Weapon is present on all damage events (`stateDelta.game.damageDealtSources[].source.name`) and on 9,437 of 9,844 kills (96%, `stateDelta.game.weaponKills`). |
| U2 | Is the Operator item id `operator`? Is equipped reliable at round start? | The id is `operator`. At `round-ended-freezetime` (live start) the full state lists the inventory of every player. 365 Operator holdings appear across 339 of 1,405 rounds (24%), so some rounds have two. `equipped` is 1 for all of them, so it carries no information. Presence in the inventory is the signal. |
| U3 | How often do full states with positions appear inside a round? | Mean 2.8 full states per round (max 13), at structural moments only. There is no continuous track. Positions come from events, so the UI calls them "engagement position". |
| U4 | Can pickup and drop events track Operator hand-offs? | No. `player-pickedUp-item` and `player-dropped-item` only occur for `spike` (2,900 and 1,423 events). Hand-offs are measured by comparing the holder at live start in consecutive rounds. |
| U5 | Can the agent-to-ability map be built from the feed? | Yes. Live-start full states list `character.id` and `abilities[].id` per player. 27 agents are covered. Ability ids are slugs. Categories still need the manual catalog (task A-04). |
| U6 | Can round type be inferred from money and loadout? | Yes, from team `loadoutValue` at live start, which has 10th, 25th, 50th, 75th and 90th percentiles of 4,350, 14,550, 22,000, 26,550 and 28,800. Round 1 and round 13 are pistol rounds. Other rounds use loadout-value buckets. Thresholds are fixed when the loader is written. |
| U7 | Which Cloud9 opponents have the most series? | NRG, G2 Esports and Sentinels with 3 each. MIBR, Leviatan Esports, FURIA and Evil Geniuses (1) have 2. Samples are small, so the UI relies on the wider tournament data (task A-13) and shows confidence labels. |

## Operator method

Holder per round is read from the inventory in the `round-ended-freezetime` full state. Operator engagement positions come from damage and kill events where the weapon is `operator`: 270 damage events and 258 kills in the Cloud9 series.

## Other observations

- Ability events carry the caster position in `actor.state.game.position` for all 48,647 casts. The supplement is still preferred for precision.
- Map bounds are in `games[].map.bounds`, in cm.
- Agent ids are lowercase slugs such as `kay/o`.

## Loader rules

- Games rolled back by `series-!started-game`, unfinished games and feed sessions that end with `valid: false` are dropped.
- Round type per team comes from team loadout value at live start. Rounds 1 and 13 are `pistol`. Below 8,000 is `eco`, below 19,000 is `force`, otherwise `full`. The cut-offs are in `tripwire/etl/round_type.py`.
- Time in round is measured from the `round-ended-freezetime` event.
- Check against `meta/games.csv` for the 28 Cloud9 series: game ids, maps, scores and round counts all match (`make data-test`).
- The supplement is missing 114 of the feed's `sky-smoke` events (the Brimstone smoke) across 6 series. For every other ability the count of supplement rows equals the count of feed events in each game (checked by `make data-test`). Missing casts are not in the `casts` table.
- Casts outside a live round (buy phase, between rounds) are dropped. Casts with `missing_both` quality are dropped. For `gap_exceeded` the frame nearest the cast is used.
- A game is flagged `low_rate` when the median spacing between the movement samples around casts is above 600 ms.
- Engagements are enemy damage and kill events inside a live round. Team damage is excluded.
