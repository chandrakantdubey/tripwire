# Validation

Ten insight claims from the Matchup Brief were recounted from the raw event feeds and the ability supplement with `scripts/verify_claims.py`. The script does not use the loader or the metrics code. It replays each feed, tracks games, rounds and sides itself, joins casts to supplement positions through `grid_event_id`, assigns the nearest stored zone centre, and counts rounds. It uses the same ability catalog, so the catalog itself is checked separately in `docs/catalog-review.md`.

The claims are the first ten utility cards for the opponents with the most rounds in the loaded data (NRG and Sentinels, one map each).

| Claim | Loaded database | Raw feed recount | Match |
|---|---|---|---|
| On attacker on lotus, NRG casts smokes from upper left 5 in 50% of rounds with a smoke agent (15 of 30 rounds). | 15 of 30 | 15 of 30 | yes |
| On attacker on lotus, NRG casts flashes from upper left 5 in 37% of rounds with a flash agent (11 of 30 rounds). | 11 of 30 | 11 of 30 | yes |
| On attacker on lotus, NRG casts stall utility from upper left 5 in 37% of rounds with a stall agent (11 of 30 rounds). | 11 of 30 | 11 of 30 | yes |
| On attacker on lotus, NRG casts recon from lower left 8 in 33% of rounds with a recon agent (10 of 30 rounds). | 10 of 30 | 10 of 30 | yes |
| On attacker on lotus, NRG casts placeable utility from lower centre 1 in 30% of rounds with a placeable agent (9 of 30 rounds). | 9 of 30 | 9 of 30 | yes |
| On defender on lotus, NRG casts smokes from lower centre 1 in 51% of rounds with a smoke agent (18 of 35 rounds). | 18 of 35 | 18 of 35 | yes |
| On defender on lotus, NRG casts recon from middle centre 3 in 40% of rounds with a recon agent (14 of 35 rounds). | 14 of 35 | 14 of 35 | yes |
| On defender on lotus, NRG casts stall utility from upper centre 2 in 40% of rounds with a stall agent (14 of 35 rounds). | 14 of 35 | 14 of 35 | yes |
| On defender on lotus, NRG casts flashes from upper centre 2 in 37% of rounds with a flash agent (13 of 35 rounds). | 13 of 35 | 13 of 35 | yes |
| On attacker on lotus, Sentinels casts smokes from upper left 5 in 56% of rounds with a smoke agent (10 of 18 rounds). | 10 of 18 | 10 of 18 | yes |

All ten claims match: both the number of rounds with a cast in the zone and the number of rounds with a matching agent.

Not yet done: a hand check of the same claims in a SQL client against raw events by the author.
