import type { Api, UtilityQuery } from '../types'

function query(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== '') search.set(key, String(value))
  }
  return search.toString()
}

async function get<T>(path: string, params: Record<string, string | number | undefined> = {}): Promise<T> {
  const response = await fetch(`${path}?${query(params)}`)
  if (!response.ok) throw new Error(`${path} failed with status ${response.status}`)
  return (await response.json()) as T
}

const utilityParams = (q: UtilityQuery) => ({ ...q })

export const httpApi: Api = {
  mode: 'live',
  meta: () => get('/api/meta'),
  teams: () => get('/api/teams'),
  maps: (team_id) => get('/api/maps', { team_id }),
  brief: (team_id, map, side) => get('/api/brief', { team_id, map, side }),
  utility: (q) => get('/api/utility', utilityParams(q)),
  utilityEvidence: (q) => get('/api/utility/evidence', utilityParams(q)),
  operator: (team_id, map, side) => get('/api/operator', { team_id, map, side }),
  operatorEvidence: (team_id, map, side, player_id, round_type) =>
    get('/api/operator/evidence', { team_id, map, side, player_id, round_type }),
  selfScout: (team_id, map) => get('/api/selfscout', { team_id, map }),
  outline: (map) => get('/api/outline', { map }),
}
