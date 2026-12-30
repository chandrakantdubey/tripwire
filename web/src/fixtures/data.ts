import type {
  Bounds,
  BriefResponse,
  HeatCell,
  InsightCard,
  OperatorResponse,
  OutlineResponse,
  Rate,
  SelfScoutResponse,
  UtilityEvidenceRound,
  UtilityResponse,
  UtilityZone,
} from '../types'

export const MAP = 'alpha-grid'
export const BOUNDS: Bounds = { min_x: 0, min_y: 0, max_x: 10000, max_y: 10000 }
const CELL = 300

export const TEAMS = [
  { team_id: 'f1', name: 'Team Orchid', n_matches: 6, n_rounds: 142, is_cloud9: false },
  { team_id: 'f2', name: 'Team Basalt', n_matches: 3, n_rounds: 64, is_cloud9: false },
  { team_id: 'f3', name: 'Home Squad', n_matches: 9, n_rounds: 198, is_cloud9: true },
]

export const ZONES = [
  { zone: 1, label: 'lower left 1', cx: 1500, cy: 1500, weight: 120 },
  { zone: 2, label: 'upper right 2', cx: 8500, cy: 8500, weight: 100 },
  { zone: 3, label: 'middle centre 3', cx: 5000, cy: 5000, weight: 90 },
  { zone: 4, label: 'upper left 4', cx: 1800, cy: 8200, weight: 60 },
  { zone: 5, label: 'lower right 5', cx: 8200, cy: 1800, weight: 50 },
]

export function rate(successes: number, total: number): Rate {
  const p = total ? successes / total : 0
  const z = 1.96
  const denom = 1 + (z * z) / total
  const centre = (p + (z * z) / (2 * total)) / denom
  const half = (z * Math.sqrt((p * (1 - p)) / total + (z * z) / (4 * total * total))) / denom
  return {
    value: total ? p : null,
    successes,
    total,
    ci_low: Math.max(0, centre - half),
    ci_high: Math.min(1, centre + half),
    confidence: total >= 25 ? 'high' : total >= 10 ? 'medium' : 'low',
  }
}

function blob(cx: number, cy: number, spread: number, scale: number): HeatCell[] {
  const cells: HeatCell[] = []
  for (let dx = -spread; dx <= spread; dx += CELL) {
    for (let dy = -spread; dy <= spread; dy += CELL) {
      const d = Math.hypot(dx, dy)
      if (d > spread) continue
      const count = Math.max(1, Math.round(scale * (1 - d / spread)))
      cells.push({
        x: Math.floor((cx + dx) / CELL) * CELL,
        y: Math.floor((cy + dy) / CELL) * CELL,
        count,
      })
    }
  }
  return cells
}

export function outlineCells(): HeatCell[] {
  const cells = new Map<string, HeatCell>()
  const add = (list: HeatCell[]) =>
    list.forEach((c) => cells.set(`${c.x}:${c.y}`, { ...c, count: (cells.get(`${c.x}:${c.y}`)?.count ?? 0) + c.count }))
  add(blob(1500, 1500, 2100, 8))
  add(blob(8500, 8500, 2100, 8))
  add(blob(5000, 5000, 2400, 6))
  add(blob(1800, 8200, 1500, 5))
  add(blob(8200, 1800, 1500, 5))
  return [...cells.values()]
}

export const outline: OutlineResponse = {
  map: MAP,
  bounds: BOUNDS,
  cell_cm: CELL,
  cells: outlineCells(),
  spawns: [
    { side: 'attacker', x: 1000, y: 1000 },
    { side: 'defender', x: 9000, y: 9000 },
  ],
  zones: ZONES,
  n_rounds: 0,
  n_matches: 0,
  n_events: 0,
}

export function utilityFixture(tFrom = 0, tTo?: number): UtilityResponse {
  const total = 40
  const zoneCounts: [number, number][] = [
    [2, 29],
    [3, 17],
    [4, 9],
    [5, 5],
  ]
  const zones: UtilityZone[] = zoneCounts.map(([zone, rounds]) => {
    const z = ZONES.find((item) => item.zone === zone)!
    return {
      zone,
      label: z.label,
      cx: z.cx,
      cy: z.cy,
      casts: rounds * 2,
      usage: rate(rounds, total),
      stated: rounds >= 8,
    }
  })
  const windowShare = tFrom >= 40 ? [0, 0, 1] : tTo !== undefined && tTo <= 20 ? [1, 0, 0] : [0.55, 0.3, 0.15]
  const events = zones.reduce((sum, z) => sum + z.casts, 0)
  return {
    n_rounds: total,
    n_matches: 6,
    n_events: events,
    zones,
    heat: [...blob(8500, 8500, 1500, 10), ...blob(5000, 5000, 1200, 6), ...blob(1800, 8200, 900, 4)],
    cell_cm: CELL,
    time_profile: [
      { from: 0, to: 20, count: Math.round(events * windowShare[0]), share: windowShare[0] },
      { from: 20, to: 40, count: Math.round(events * windowShare[1]), share: windowShare[1] },
      { from: 40, to: null, count: Math.round(events * windowShare[2]), share: windowShare[2] },
    ],
    precision: { label: 'mixed', low_rate_games: 2, high_rate_games: 7 },
    bounds: BOUNDS,
  }
}

export function utilityEvidenceFixture(zone: number | undefined): UtilityEvidenceRound[] {
  const count = zone === 2 ? 29 : zone === 3 ? 17 : zone ? 9 : 40
  return Array.from({ length: count }, (_, i) => ({
    series_id: `s${100 + (i % 6)}`,
    event: 'Fixture Open',
    date: `2025-03-${String(1 + (i % 6) * 3).padStart(2, '0')}`,
    game_id: `g${i % 6}`,
    round: 1 + i,
    time_in_round: 6 + (i % 5) * 4.5,
    side: i % 2 ? 'defender' : 'attacker',
    casts: 1 + (i % 3 === 0 ? 1 : 0),
    result: i % 3 === 0 ? 'lost' : 'won',
  }))
}

export const operator: OperatorResponse = {
  n_rounds: 142,
  n_matches: 6,
  n_events: 34,
  n_rounds_with_operator: 48,
  buy_rate: {
    pistol: rate(0, 12),
    eco: rate(1, 18),
    force: rate(6, 30),
    full: rate(41, 82),
  },
  holders_by_player: [
    { player_id: 'p1', name: 'player one', agent: 'agent-a', rounds: 31, share: rate(31, 48) },
    { player_id: 'p2', name: 'player two', agent: 'agent-b', rounds: 12, share: rate(12, 48) },
    { player_id: 'p3', name: 'player three', agent: 'agent-c', rounds: 5, share: rate(5, 48) },
  ],
  holders_by_agent: [
    { agent: 'agent-a', rounds: 31, share: rate(31, 48) },
    { agent: 'agent-b', rounds: 12, share: rate(12, 48) },
    { agent: 'agent-c', rounds: 5, share: rate(5, 48) },
  ],
  handoff: { ...rate(7, 30), rounds: [] },
  windows: [
    { from: 0, to: 20, count: 11, mean_aggression: 0.64 },
    { from: 20, to: 40, count: 15, mean_aggression: 0.41 },
    { from: 40, to: null, count: 8, mean_aggression: 0.22 },
  ],
  aggression_by_player: [
    { player_id: 'p1', mean_aggression: 0.58, n_engagements: 22 },
    { player_id: 'p2', mean_aggression: 0.33, n_engagements: 9 },
    { player_id: 'p3', mean_aggression: 0.12, n_engagements: 3 },
  ],
  engagement_bins: [
    ...blob(6500, 6500, 900, 3).map((c) => ({ window: 0, ...c })),
    ...blob(7800, 7800, 900, 3).map((c) => ({ window: 1, ...c })),
    ...blob(8800, 8800, 600, 2).map((c) => ({ window: 2, ...c })),
  ],
  bounds: BOUNDS,
}

export function briefFixture(teamId: string, side: 'attacker' | 'defender'): BriefResponse {
  const cards: InsightCard[] = [
    {
      kind: 'utility',
      sentence: `On ${side} on ${MAP}, Team Orchid casts placeable utility from upper right 2 in 73% of rounds with a placeable agent (29 of 40 rounds).`,
      category: 'placeable',
      zone: 2,
      zone_label: 'upper right 2',
      role: 'forward',
      n_rounds: 40,
      n_matches: 6,
      n_events: 58,
      confidence: 'high',
      ci: [0.57, 0.84],
      evidence: { type: 'utility', team_id: teamId, map: MAP, category: 'placeable', side, zone: 2 },
      response: {
        label: 'Suggested response',
        rule: 'placeable-attacker-forward',
        text: 'Expect an early device on the approach to their spawn. Hold angles that cover that area before moving through.',
        caveat: 'Cast position is where the player stood, not where the device sits.',
        triggered_by: { rounds: 29, rate: 0.73, min_rounds: 8, min_rate: 0.3 },
      },
    },
    {
      kind: 'utility',
      sentence: `On ${side} on ${MAP}, Team Orchid casts recon from middle centre 3 in 52% of rounds with a recon agent (21 of 40 rounds).`,
      category: 'recon',
      zone: 3,
      zone_label: 'middle centre 3',
      role: 'middle',
      n_rounds: 40,
      n_matches: 6,
      n_events: 44,
      confidence: 'high',
      ci: [0.37, 0.67],
      evidence: { type: 'utility', team_id: teamId, map: MAP, category: 'recon', side, zone: 3 },
      response: null,
    },
    {
      kind: 'operator',
      sentence: 'Team Orchid bought an Operator in 50% of full-buy rounds (41 of 82 rounds).',
      n_rounds: 142,
      n_matches: 6,
      n_events: 48,
      confidence: 'high',
      ci: [0.39, 0.61],
      evidence: { type: 'operator', team_id: teamId, map: MAP },
      response: null,
    },
    {
      kind: 'operator',
      sentence: 'player one (agent-a) held the Operator in 65% of the rounds Team Orchid had one (31 of 48 rounds).',
      n_rounds: 142,
      n_matches: 6,
      n_events: 48,
      confidence: 'high',
      ci: [0.5, 0.77],
      evidence: { type: 'operator', team_id: teamId, map: MAP },
      response: null,
    },
  ]
  return {
    team_id: teamId,
    team: TEAMS.find((t) => t.team_id === teamId)?.name ?? teamId,
    map: MAP,
    side,
    cards,
    n_cards: cards.length,
    n_rounds: 142,
    n_matches: 6,
    n_events: cards.reduce((sum, c) => sum + c.n_events, 0),
  }
}

export function selfScoutFixture(teamId: string): SelfScoutResponse {
  return {
    team_id: teamId,
    team: TEAMS.find((t) => t.team_id === teamId)?.name ?? teamId,
    map: MAP,
    predictability: 0.46,
    n_rounds: 118,
    n_matches: 9,
    n_events: 410,
    habits: [
      {
        side: 'defender',
        category: 'placeable',
        predictability: 0.71,
        casts: 64,
        n_rounds: 31,
        confidence: 'high',
        top_zone: 2,
        sentence: `On defender on ${MAP}, Home Squad casts placeable utility from upper right 2 in 78% of those casts (50 of 64 casts in 31 rounds).`,
        evidence: { type: 'utility', team_id: teamId, map: MAP, category: 'placeable', side: 'defender', zone: 2 },
      },
      {
        side: 'attacker',
        category: 'smoke',
        predictability: 0.52,
        casts: 80,
        n_rounds: 38,
        confidence: 'high',
        top_zone: 3,
        sentence: `On attacker on ${MAP}, Home Squad casts smokes from middle centre 3 in 55% of those casts (44 of 80 casts in 38 rounds).`,
        evidence: { type: 'utility', team_id: teamId, map: MAP, category: 'smoke', side: 'attacker', zone: 3 },
      },
      {
        side: 'attacker',
        category: 'flash',
        predictability: 0.33,
        casts: 52,
        n_rounds: 29,
        confidence: 'high',
        top_zone: 4,
        sentence: `On attacker on ${MAP}, Home Squad casts flashes from upper left 4 in 40% of those casts (21 of 52 casts in 29 rounds).`,
        evidence: { type: 'utility', team_id: teamId, map: MAP, category: 'flash', side: 'attacker', zone: 4 },
      },
    ],
  }
}
