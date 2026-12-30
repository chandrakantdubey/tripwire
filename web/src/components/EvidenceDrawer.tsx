import { useApp } from '../context'
import { useRemote } from '../hooks'
import { Counts, EmptyState, ErrorState, Loading } from './common'
import type { EvidenceSpec, OperatorEvidenceRound, UtilityEvidenceRound } from '../types'

function UtilityTable({ spec }: { spec: EvidenceSpec }) {
  const { api } = useApp()
  const { data, error, loading, reload } = useRemote(
    () =>
      api.utilityEvidence({
        team_id: spec.team_id,
        map: spec.map,
        category: spec.category ?? 'placeable',
        side: spec.side,
        zone: spec.zone,
      }),
    [spec],
  )
  if (loading && !data) return <Loading what="rounds" />
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data || data.rounds.length === 0) return <EmptyState message="No rounds match this selection." />
  return (
    <>
      <Counts {...data} />
      <table>
        <thead>
          <tr>
            <th>Event</th>
            <th>Date</th>
            <th>Round</th>
            <th>Time in round</th>
            <th>Side</th>
            <th>Casts</th>
            <th>Result</th>
          </tr>
        </thead>
        <tbody>
          {data.rounds.map((r: UtilityEvidenceRound) => (
            <tr key={`${r.game_id}-${r.round}`}>
              <td>{r.event}</td>
              <td>{r.date}</td>
              <td>{r.round}</td>
              <td>{r.time_in_round.toFixed(1)} s</td>
              <td>{r.side}</td>
              <td>{r.casts}</td>
              <td>{r.result}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}

function OperatorTable({ spec }: { spec: EvidenceSpec }) {
  const { api } = useApp()
  const { data, error, loading, reload } = useRemote(
    () => api.operatorEvidence(spec.team_id, spec.map, spec.side),
    [spec],
  )
  if (loading && !data) return <Loading what="rounds" />
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data || data.rounds.length === 0) return <EmptyState message="No rounds match this selection." />
  return (
    <>
      <Counts {...data} />
      <table>
        <thead>
          <tr>
            <th>Event</th>
            <th>Date</th>
            <th>Round</th>
            <th>Side</th>
            <th>Round type</th>
            <th>Holder</th>
            <th>Result</th>
          </tr>
        </thead>
        <tbody>
          {data.rounds.map((r: OperatorEvidenceRound) => (
            <tr key={`${r.game_id}-${r.round}`}>
              <td>{r.event}</td>
              <td>{r.date}</td>
              <td>{r.round}</td>
              <td>{r.side}</td>
              <td>{r.round_type}</td>
              <td>{r.holder}</td>
              <td>{r.result}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}

export function EvidenceDrawer() {
  const { evidence, closeEvidence } = useApp()
  if (!evidence) return null
  return (
    <aside className="drawer" aria-label="Evidence">
      <header>
        <h2>Rounds behind this number</h2>
        <button onClick={closeEvidence} aria-label="Close evidence">
          Close
        </button>
      </header>
      <p className="note">Round references only. Raw events are not shown.</p>
      {evidence.type === 'utility' ? <UtilityTable spec={evidence} /> : <OperatorTable spec={evidence} />}
    </aside>
  )
}
