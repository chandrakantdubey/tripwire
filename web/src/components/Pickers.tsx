import { useEffect, useMemo } from 'react'
import { useRemote } from '../hooks'
import { useApp } from '../context'
import type { Side } from '../types'

export function Pickers() {
  const { api, selection, update } = useApp()
  const teams = useRemote(() => api.teams(), [api])
  const maps = useRemote(selection.team ? () => api.maps(selection.team) : null, [api, selection.team])
  const list = useMemo(() => teams.data?.teams ?? [], [teams.data])
  const cloud9 = list.find((t) => t.is_cloud9)

  useEffect(() => {
    if (!selection.team && list.length) {
      const first = list.find((t) => !t.is_cloud9) ?? list[0]
      update({ team: first.team_id })
    }
  }, [list, selection.team, update])

  useEffect(() => {
    const options = maps.data?.maps ?? []
    if (options.length && !options.some((m) => m.map === selection.map)) update({ map: options[0].map })
  }, [maps.data, selection.map, update])

  const selfScout = cloud9 !== undefined && selection.team === cloud9.team_id

  return (
    <div className="pickers" role="group" aria-label="Selection">
      <label>
        Opponent
        <select value={selection.team} onChange={(e) => update({ team: e.target.value, map: '' })}>
          {list.map((t) => (
            <option key={t.team_id} value={t.team_id}>
              {t.name} ({t.n_matches} matches)
            </option>
          ))}
        </select>
      </label>
      <label>
        Map
        <select value={selection.map} onChange={(e) => update({ map: e.target.value })}>
          {(maps.data?.maps ?? []).map((m) => (
            <option key={m.map} value={m.map}>
              {m.map} ({m.n_rounds} rounds)
            </option>
          ))}
        </select>
      </label>
      <fieldset>
        <legend>Side</legend>
        {(['attacker', 'defender'] as Side[]).map((s) => (
          <label key={s} className="inline">
            <input type="radio" name="side" checked={selection.side === s} onChange={() => update({ side: s })} />
            {s}
          </label>
        ))}
      </fieldset>
      {cloud9 && (
        <label className="inline">
          <input
            type="checkbox"
            checked={selfScout}
            onChange={(e) => {
              const target = e.target.checked ? cloud9 : (list.find((t) => !t.is_cloud9) ?? cloud9)
              update({ team: target.team_id, map: '' })
            }}
          />
          Self-scout
        </label>
      )}
    </div>
  )
}
