import { useState } from 'react'
import { MapCanvas } from '../components/MapCanvas'
import { Counts, EmptyState, ErrorState, Loading, RateStat } from '../components/common'
import { percent } from '../format'
import { useRemote } from '../hooks'
import { useApp } from '../context'

const WINDOW_COLORS = ['#1d6fa5', '#b5651d', '#6b3fa0']
const WINDOW_LABELS = ['0 to 20 s', '20 to 40 s', '40 s and later']
const ROUND_TYPES = ['pistol', 'eco', 'force', 'full']

export function Operator() {
  const { api, selection, openEvidence } = useApp()
  const [view, setView] = useState<'player' | 'agent'>('player')
  const ready = Boolean(selection.team)
  const map = selection.map || undefined
  const profile = useRemote(
    ready ? () => api.operator(selection.team, map, selection.side) : null,
    [api, selection.team, map, selection.side],
  )
  const outline = useRemote(map ? () => api.outline(map) : null, [api, map])

  if (!ready || (profile.loading && !profile.data)) return <Loading what="the Operator profile" />
  if (profile.error) return <ErrorState error={profile.error} onRetry={profile.reload} />
  const data = profile.data
  if (!data) return null
  if (data.n_rounds_with_operator === 0) {
    return <EmptyState message="This team had no Operator at live start in the selected rounds." />
  }
  const names = new Map(data.holders_by_player.map((h) => [h.player_id, h.name]))
  const layers = [0, 1, 2].map((w) => ({
    color: WINDOW_COLORS[w],
    cells: data.engagement_bins.filter((b) => b.window === w).map((b) => ({ x: b.x, y: b.y, count: b.count })),
  }))
  const evidence = { type: 'operator' as const, team_id: selection.team, map: selection.map, side: selection.side }

  return (
    <section className="operator-layout" aria-labelledby="operator-title">
      <h1 id="operator-title">Operator Profile</h1>
      <Counts n_rounds={data.n_rounds} n_matches={data.n_matches} n_events={data.n_events} />
      <p className="note">
        Operator rounds: {data.n_rounds_with_operator} of {data.n_rounds}. Engagement positions are where the
        Operator holder fired, not a continuous track.
      </p>
      <button onClick={() => openEvidence(evidence)}>Show rounds with an Operator</button>

      <h2>Buy rate by round type</h2>
      <div className="stat-grid">
        {ROUND_TYPES.map((t) => (
          <RateStat key={t} label={t} rate={data.buy_rate[t]} />
        ))}
      </div>

      <h2>Holder</h2>
      <div className="tabs" role="tablist">
        {(['player', 'agent'] as const).map((v) => (
          <button key={v} role="tab" aria-selected={view === v} onClick={() => setView(v)}>
            By {v}
          </button>
        ))}
      </div>
      <div className="stat-grid">
        {view === 'player'
          ? data.holders_by_player.map((h) => (
              <RateStat key={h.player_id} label={`${h.name} (${h.agent})`} rate={h.share} />
            ))
          : data.holders_by_agent.map((h) => <RateStat key={h.agent} label={h.agent} rate={h.share} />)}
      </div>

      <h2>Hand-offs</h2>
      <RateStat label="Holder changed between consecutive Operator rounds" rate={data.handoff} unit="round pairs" />

      <h2>Aggression by time window</h2>
      <p className="note">0 means the first engagement was at the team's spawn, 1 means at the opposing spawn.</p>
      <table>
        <thead>
          <tr>
            <th>Window</th>
            <th>First engagements</th>
            <th>Mean aggression</th>
          </tr>
        </thead>
        <tbody>
          {data.windows.map((w, i) => (
            <tr key={w.from}>
              <td>
                <span className="swatch" style={{ background: WINDOW_COLORS[i] }} /> {WINDOW_LABELS[i]}
              </td>
              <td>{w.count}</td>
              <td>{w.mean_aggression === null ? 'n/a' : w.mean_aggression.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {map && data.bounds && (
        <MapCanvas
          outline={outline.data}
          bounds={data.bounds}
          heat={[]}
          heatCellCm={outline.data?.cell_cm ?? 300}
          layers={layers}
          label="Operator engagement positions by time window"
        />
      )}

      <h2>Aggression by player</h2>
      {data.aggression_by_player.map((g) => (
        <div key={g.player_id} className="gauge-row">
          <span>{names.get(g.player_id) ?? g.player_id}</span>
          <span className="gauge" role="meter" aria-valuemin={0} aria-valuemax={1} aria-valuenow={g.mean_aggression}>
            <span style={{ width: `${g.mean_aggression * 100}%` }} />
          </span>
          <span>
            {percent(g.mean_aggression)} over {g.n_engagements} engagements
          </span>
        </div>
      ))}
    </section>
  )
}
