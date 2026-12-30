import { ConfidenceChip, Counts, EmptyState, ErrorState, Loading } from '../components/common'
import { useRemote } from '../hooks'
import { useApp } from '../context'

export function SelfScout() {
  const { api, selection, openEvidence } = useApp()
  const ready = Boolean(selection.team && selection.map)
  const scout = useRemote(
    ready ? () => api.selfScout(selection.team, selection.map) : null,
    [api, selection.team, selection.map],
  )
  if (!ready || (scout.loading && !scout.data)) return <Loading what="self-scout" />
  if (scout.error) return <ErrorState error={scout.error} onRetry={scout.reload} />
  const data = scout.data
  if (!data) return null
  if (data.predictability === null) {
    return <EmptyState message="Not enough utility casts on this map to score predictability." />
  }
  return (
    <section aria-labelledby="scout-title">
      <h1 id="scout-title">
        Self-Scout: {data.team} on {data.map}
      </h1>
      <div className="score">
        <span className="score-value">{Math.round(data.predictability * 100)}</span>
        <span>predictability out of 100</span>
      </div>
      <p className="note">
        1 minus normalised entropy of where casts happen across zones. 100 means every cast in a category comes from
        one zone.
      </p>
      <Counts n_rounds={data.n_rounds} n_matches={data.n_matches} n_events={data.n_events} />
      <h2>Most predictable habits</h2>
      {data.habits.map((h) => (
        <article key={`${h.side}-${h.category}`} className="card">
          <div className="card-body">
            <p className="sentence">{h.sentence}</p>
            <div className="card-meta">
              <ConfidenceChip level={h.confidence} />
              <span className="chip chip-neutral">predictability {Math.round(h.predictability * 100)}</span>
            </div>
            <div className="actions">
              <button onClick={() => openEvidence(h.evidence)}>Show evidence</button>
            </div>
          </div>
        </article>
      ))}
    </section>
  )
}
