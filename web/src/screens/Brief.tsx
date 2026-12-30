import { MapCanvas } from '../components/MapCanvas'
import { ConfidenceChip, Counts, EmptyState, ErrorState, Loading } from '../components/common'
import { useRemote } from '../hooks'
import { exportBriefPng } from '../export'
import { useApp } from '../context'
import type { InsightCard } from '../types'

function CardHeat({ card }: { card: InsightCard }) {
  const { api } = useApp()
  const spec = card.evidence
  const isUtility = spec.type === 'utility'
  const utility = useRemote(
    isUtility
      ? () => api.utility({ team_id: spec.team_id, map: spec.map, category: spec.category ?? 'placeable', side: spec.side })
      : null,
    [spec],
  )
  const outline = useRemote(() => api.outline(spec.map), [spec.map])
  if (!isUtility) return null
  return (
    <MapCanvas
      outline={outline.data}
      bounds={utility.data?.bounds ?? null}
      heat={utility.data?.heat ?? []}
      heatCellCm={utility.data?.cell_cm ?? 300}
      size={150}
      label={`Small heatmap for ${card.category}`}
    />
  )
}

function Card({ card }: { card: InsightCard }) {
  const { openEvidence, update } = useApp()
  const spec = card.evidence
  return (
    <article className="card">
      <div className="card-body">
        <p className="sentence">{card.sentence}</p>
        <div className="card-meta">
          <ConfidenceChip level={card.confidence} />
          <span className="chip chip-neutral">n = {card.n_rounds} rounds</span>
        </div>
        <Counts n_rounds={card.n_rounds} n_matches={card.n_matches} n_events={card.n_events} />
        {card.response && (
          <div className="response">
            <strong>{card.response.label}.</strong> {card.response.text}
            <div className="caveat">
              {card.response.caveat} Triggered by {card.response.triggered_by.rounds} rounds at{' '}
              {Math.round(card.response.triggered_by.rate * 100)}% (rule needs at least{' '}
              {card.response.triggered_by.min_rounds} rounds at{' '}
              {Math.round(card.response.triggered_by.min_rate * 100)}%).
            </div>
          </div>
        )}
        <div className="actions no-print">
          <button onClick={() => openEvidence(spec)}>Show evidence</button>
          {spec.type === 'utility' && (
            <button
              onClick={() =>
                update({ tab: 'utility', category: spec.category ?? 'placeable', side: spec.side ?? 'attacker' })
              }
            >
              Open in Utility Map
            </button>
          )}
          {spec.type === 'operator' && <button onClick={() => update({ tab: 'operator' })}>Open Operator Profile</button>}
        </div>
      </div>
      <CardHeat card={card} />
    </article>
  )
}

export function Brief() {
  const { api, selection } = useApp()
  const ready = Boolean(selection.team && selection.map)
  const brief = useRemote(
    ready ? () => api.brief(selection.team, selection.map, selection.side) : null,
    [api, selection.team, selection.map, selection.side],
  )
  if (!ready || (brief.loading && !brief.data)) return <Loading what="the brief" />
  if (brief.error) return <ErrorState error={brief.error} onRetry={brief.reload} />
  const data = brief.data
  if (!data) return null
  return (
    <section aria-labelledby="brief-title" className="print-page">
      <header className="section-head">
        <h1 id="brief-title">
          {data.team} on {data.map}, {data.side}
        </h1>
        <div className="actions no-print">
          <button onClick={() => window.print()}>Print or save as PDF</button>
          <button onClick={() => exportBriefPng(data)}>Download PNG</button>
        </div>
      </header>
      {data.cards.length === 0 ? (
        <EmptyState message="Not enough rounds for a headline insight on this map and side. Try another side or map." />
      ) : (
        <>
          <Counts n_rounds={data.n_rounds} n_matches={data.n_matches} n_events={data.n_events} />
          {data.cards.map((card, i) => (
            <Card key={`${card.sentence}-${i}`} card={card} />
          ))}
        </>
      )}
      <p className="note print-only">Match data provided by GRID. Not endorsed by Riot Games.</p>
    </section>
  )
}
