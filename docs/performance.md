# Performance

Measured with `curl` against the running API on the full local database (139 series, 197,005 casts, 240,818 engagements), warm, G2 Esports on lotus, median of three runs.

| Endpoint | Time |
|---|---:|
| `/api/utility` (smoke, attacker) | 32 ms |
| `/api/brief` (five cards) | 141 ms |
| `/api/operator` | 24 ms |
| `/api/selfscout` | 85 ms |
| `/api/outline` | 20 ms |

The utility query target is under 300 ms warm and the brief target is under one second.

Loading: the 28 Cloud9 series take about 3 to 15 minutes depending on machine load, and the 111 additional VCT Americas and Masters series took about 15 minutes with 3 worker processes. Feeds are streamed line by line. Parsing the largest series loaded here (2.2 MB compressed, 5 games, 3,234 casts) peaked at 87 MB resident.
