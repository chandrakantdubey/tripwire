import {
  MAP,
  TEAMS,
  ZONES,
  briefFixture,
  operator,
  outline,
  selfScoutFixture,
  utilityEvidenceFixture,
  utilityFixture,
} from '../fixtures/data'
import type { Api, OperatorEvidenceRound } from '../types'

const counts = { n_rounds: 0, n_matches: 0, n_events: 0 }

function operatorRounds(): OperatorEvidenceRound[] {
  return Array.from({ length: 48 }, (_, i) => ({
    series_id: `s${100 + (i % 6)}`,
    event: 'Fixture Open',
    date: `2025-03-${String(1 + (i % 6) * 3).padStart(2, '0')}`,
    game_id: `g${i % 6}`,
    round: 2 + i,
    side: i % 2 ? 'defender' : 'attacker',
    round_type: i % 5 === 0 ? 'force' : 'full',
    holder: i % 3 === 0 ? 'player two' : 'player one',
    result: i % 4 === 0 ? 'lost' : 'won',
  }))
}

export const fixtureApi: Api = {
  mode: 'fixtures',
  meta: async () => ({
    ...counts,
    attribution: 'Synthetic fixture data. Not derived from match data.',
    categories: ['placeable', 'recon', 'smoke', 'flash', 'stall'],
    headline_categories: ['placeable', 'recon', 'smoke', 'flash', 'stall'],
    agents: ['agent-a', 'agent-b', 'agent-c'],
  }),
  teams: async () => ({ teams: TEAMS, n_rounds: 404, n_matches: 18, n_events: TEAMS.length }),
  maps: async () => ({
    maps: [{ map: MAP, n_matches: 6, n_rounds: 142 }],
    n_rounds: 142,
    n_matches: 6,
    n_events: 1,
  }),
  brief: async (teamId, _map, side) => briefFixture(teamId, side),
  utility: async (q) => utilityFixture(q.t_from, q.t_to),
  utilityEvidence: async (q) => {
    const rounds = utilityEvidenceFixture(q.zone)
    return { rounds, n_rounds: rounds.length, n_matches: 6, n_events: rounds.reduce((s, r) => s + r.casts, 0) }
  },
  operator: async () => operator,
  operatorEvidence: async () => {
    const rounds = operatorRounds()
    return { rounds, n_rounds: rounds.length, n_matches: 6, n_events: rounds.length }
  },
  selfScout: async (teamId) => selfScoutFixture(teamId),
  outline: async () => ({ ...outline, zones: ZONES }),
}
