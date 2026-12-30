# API

FastAPI serves aggregates only. Interactive documentation is at `/docs` while the API runs (`make dev-api`). Every response carries `n_rounds`, `n_matches` and `n_events`.

| Endpoint | Purpose |
|---|---|
| `GET /api/meta` | Counts, categories, agents, data attribution |
| `GET /api/teams` | Teams with series and round counts |
| `GET /api/maps?team_id` | Maps a team has played |
| `GET /api/brief?team_id&map&side` | Up to five insight cards |
| `GET /api/utility?team_id&map&category[&side&agent&t_from&t_to]` | Zones ranked by usage, heat bins, time profile, precision |
| `GET /api/utility/evidence?...&zone` | Rounds behind a zone |
| `GET /api/operator?team_id[&map&side]` | Buy rate, holders, hand-offs, aggression, engagement bins |
| `GET /api/operator/evidence?team_id[&map&side&player_id&round_type]` | Rounds with an Operator |
| `GET /api/selfscout?team_id&map` | Predictability score and top habits |
| `GET /api/outline?map` | Neutral map outline from position density, spawns, zones |

TypeScript types for these responses are in `web/src/types.ts`. The web app has a fixture mode (`?fixtures=1`) that uses hand-made data in `web/src/fixtures`.
