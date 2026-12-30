import { useMemo, useState } from 'react'
import { MapCanvas } from '../components/MapCanvas'
import { Counts, EmptyState, ErrorState, Loading, PrecisionBadge, RateStat } from '../components/common'
import { useRemote } from '../hooks'
import { useApp } from '../context'
import type { UtilityZone } from '../types'
import { percent } from '../format'
import { WINDOWS } from '../windows'

const TOP_POSITIONS = 8

export function Utility() {
  const { api, selection, update, openEvidence } = useApp()
  const [picked, setPicked] = useState<{ key: string; zone: number } | null>(null)
  const meta = useRemote(() => api.meta(), [api])
  const win = WINDOWS[selection.window] ?? WINDOWS.all
  const ready = Boolean(selection.team && selection.map)
  const query = useMemo(
    () => ({
      team_id: selection.team,
      map: selection.map,
      category: selection.category,
      side: selection.side,
      agent: selection.agent || undefined,
      t_from: win.from,
      t_to: win.to,
    }),
    [selection, win],
  )
  const usage = useRemote(ready ? () => api.utility(query) : null, [api, query, ready])
  const outline = useRemote(ready ? () => api.outline(selection.map) : null, [api, selection.map, ready])

  const pickKey = `${selection.team}:${selection.map}:${selection.category}:${selection.side}`
  const zone = picked?.key === pickKey ? picked.zone : undefined
  const setZone = (z: number) => setPicked({ key: pickKey, zone: z })

  const categories = meta.data?.headline_categories ?? ['placeable', 'recon', 'smoke', 'flash', 'stall']
  const data = usage.data
  const stated = (data?.zones ?? []).filter((z) => z.stated)
  const shown = stated.slice(0, TOP_POSITIONS)
  const rest = (data?.zones ?? []).filter((z) => !shown.includes(z))
  const markers = shown.map((z) => ({ zone: z.zone, cx: z.cx, cy: z.cy }))

  const renderZone = (z: UtilityZone) => (
      <li key={z.zone} className={z.zone === zone ? 'selected' : ''}>
        <button className="plain" onClick={() => setZone(z.zone)}>
          Zone {z.zone}: {z.label}
        </button>
        {z.stated ? (
          <RateStat label="Rounds with a cast here" rate={z.usage} />
        ) : (
          <p className="note">
            Seen in {z.usage.successes} of {z.usage.total} rounds. Fewer than 8 rounds, so no percentage is stated.
          </p>
        )}
        <button
          onClick={() =>
            openEvidence({
              type: 'utility',
              team_id: selection.team,
              map: selection.map,
              category: selection.category,
              side: selection.side,
              zone: z.zone,
            })
          }
        >
          Show rounds
        </button>
      </li>
  )

  return (
    <section className="utility-layout" aria-labelledby="utility-title">
      <h1 id="utility-title" className="sr-only">
        Utility Map
      </h1>
      <form className="filters" aria-label="Filters" onSubmit={(e) => e.preventDefault()}>
        <label>
          Ability category
          <select value={selection.category} onChange={(e) => update({ category: e.target.value })}>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </label>
        <label>
          Agent
          <select value={selection.agent} onChange={(e) => update({ agent: e.target.value })}>
            <option value="">Any agent</option>
            {(meta.data?.agents ?? []).map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </label>
        <label>
          Time window
          <select value={selection.window} onChange={(e) => update({ window: e.target.value })}>
            {Object.entries(WINDOWS).map(([key, w]) => (
              <option key={key} value={key}>
                {w.label}
              </option>
            ))}
          </select>
        </label>
        {data && (
          <div>
            <h3>Time profile</h3>
            {data.time_profile.map((w) => (
              <div key={w.from} className="bar-row">
                <span>{w.to === null ? `${w.from} s+` : `${w.from} to ${w.to} s`}</span>
                <span className="bar">
                  <span style={{ width: `${(w.share ?? 0) * 100}%` }} />
                </span>
                <span>
                  {percent(w.share)} ({w.count})
                </span>
              </div>
            ))}
          </div>
        )}
      </form>

      <div className="map-column">
        {usage.error && <ErrorState error={usage.error} onRetry={usage.reload} />}
        {!data && !usage.error && <Loading what="utility" />}
        {data && (
          <>
            <MapCanvas
              outline={outline.data}
              bounds={data.bounds}
              heat={data.heat}
              heatCellCm={data.cell_cm}
              markers={markers}
              selectedZone={zone}
              onSelectZone={setZone}
              label={`Heatmap of ${selection.category} casts`}
            />
            <div className="map-foot">
              <PrecisionBadge label={data.precision.label} />
              <Counts n_rounds={data.n_rounds} n_matches={data.n_matches} n_events={data.n_events} />
            </div>
          </>
        )}
      </div>

      <div className="ranked">
        <h2>Top positions</h2>
        {data && data.zones.length === 0 && <EmptyState message="No casts match these filters." />}
        <ol>
          {shown.map(renderZone)}
        </ol>
        {rest.length > 0 && (
          <details>
            <summary>{rest.length} more positions, most with fewer than 8 rounds</summary>
            <ol>
              {rest.map(renderZone)}
            </ol>
          </details>
        )}
      </div>
    </section>
  )
}
