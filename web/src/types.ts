export type Side = 'attacker' | 'defender'
export type Confidence = 'low' | 'medium' | 'high'

export interface Counts {
  n_rounds: number
  n_matches: number
  n_events: number
}

export interface Rate {
  value: number | null
  successes: number
  total: number
  ci_low: number
  ci_high: number
  confidence: Confidence
}

export interface Bounds {
  min_x: number
  min_y: number
  max_x: number
  max_y: number
}

export interface Team {
  team_id: string
  name: string
  n_matches: number
  n_rounds: number
  is_cloud9: boolean
}

export interface TeamsResponse extends Counts {
  teams: Team[]
}

export interface MapSummary {
  map: string
  n_matches: number
  n_rounds: number
}

export interface MapsResponse extends Counts {
  maps: MapSummary[]
}

export interface EvidenceSpec {
  type: 'utility' | 'operator'
  team_id: string
  map: string
  category?: string
  side?: Side
  zone?: number
}

export interface SuggestedResponse {
  label: string
  rule: string
  text: string
  caveat: string
  triggered_by: { rounds: number; rate: number; min_rounds: number; min_rate: number }
}

export interface InsightCard extends Counts {
  kind: 'utility' | 'operator'
  sentence: string
  category?: string
  zone?: number
  zone_label?: string
  role?: string | null
  confidence: Confidence
  ci: [number, number]
  evidence: EvidenceSpec
  response: SuggestedResponse | null
}

export interface BriefResponse extends Counts {
  team_id: string
  team: string
  map: string
  side: Side
  cards: InsightCard[]
  n_cards: number
}

export interface HeatCell {
  x: number
  y: number
  count: number
}

export interface UtilityZone {
  zone: number
  label: string
  cx: number
  cy: number
  casts: number
  usage: Rate
  stated: boolean
}

export interface TimeWindow {
  from: number
  to: number | null
  count: number
  share: number | null
}

export interface UtilityResponse extends Counts {
  zones: UtilityZone[]
  heat: HeatCell[]
  cell_cm: number
  time_profile: TimeWindow[]
  precision: { label: string; low_rate_games: number; high_rate_games: number }
  bounds: Bounds | null
}

export interface UtilityEvidenceRound {
  series_id: string
  event: string
  date: string
  game_id: string
  round: number
  time_in_round: number
  side: Side
  casts: number
  result: 'won' | 'lost'
}

export interface OperatorEvidenceRound {
  series_id: string
  event: string
  date: string
  game_id: string
  round: number
  side: Side
  round_type: string
  holder: string
  result: 'won' | 'lost'
}

export interface EvidenceResponse<T> extends Counts {
  rounds: T[]
}

export interface HolderRow {
  player_id: string
  name: string
  agent: string
  rounds: number
  share: Rate
}

export interface OperatorResponse extends Counts {
  n_rounds_with_operator: number
  buy_rate: Record<string, Rate>
  holders_by_player: HolderRow[]
  holders_by_agent: { agent: string; rounds: number; share: Rate }[]
  handoff: Rate & { rounds: { game_id: string; round: number }[] }
  windows: { from: number; to: number | null; count: number; mean_aggression: number | null }[]
  aggression_by_player: { player_id: string; mean_aggression: number; n_engagements: number }[]
  engagement_bins: { window: number; x: number; y: number; count: number }[]
  bounds: Bounds | null
}

export interface Habit {
  side: Side
  category: string
  predictability: number
  casts: number
  n_rounds: number
  confidence: Confidence
  top_zone: number
  sentence: string
  evidence: EvidenceSpec
}

export interface SelfScoutResponse extends Counts {
  team_id: string
  team: string
  map: string
  predictability: number | null
  habits: Habit[]
}

export interface OutlineResponse extends Counts {
  map: string
  bounds: Bounds
  cell_cm: number
  cells: HeatCell[]
  spawns: { side: Side; x: number; y: number }[]
  zones: { zone: number; label: string; cx: number; cy: number; weight: number }[]
}

export interface MetaResponse extends Counts {
  attribution: string
  categories: string[]
  headline_categories: string[]
  agents: string[]
}

export interface UtilityQuery {
  team_id: string
  map: string
  category: string
  side?: Side
  agent?: string
  t_from?: number
  t_to?: number
  zone?: number
}

export interface Api {
  mode: 'live' | 'fixtures'
  meta(): Promise<MetaResponse>
  teams(): Promise<TeamsResponse>
  maps(teamId: string): Promise<MapsResponse>
  brief(teamId: string, map: string, side: Side): Promise<BriefResponse>
  utility(q: UtilityQuery): Promise<UtilityResponse>
  utilityEvidence(q: UtilityQuery): Promise<EvidenceResponse<UtilityEvidenceRound>>
  operator(teamId: string, map?: string, side?: Side): Promise<OperatorResponse>
  operatorEvidence(
    teamId: string,
    map?: string,
    side?: Side,
    playerId?: string,
    roundType?: string,
  ): Promise<EvidenceResponse<OperatorEvidenceRound>>
  selfScout(teamId: string, map: string): Promise<SelfScoutResponse>
  outline(map: string): Promise<OutlineResponse>
}
