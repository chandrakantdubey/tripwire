import type { Side } from './types'

export type Tab = 'brief' | 'utility' | 'operator' | 'selfscout'
export const TABS: { id: Tab; label: string }[] = [
  { id: 'brief', label: 'Matchup Brief' },
  { id: 'utility', label: 'Utility Map' },
  { id: 'operator', label: 'Operator Profile' },
  { id: 'selfscout', label: 'Self-Scout' },
]

export interface Selection {
  tab: Tab
  team: string
  map: string
  side: Side
  category: string
  agent: string
  window: string
}

const DEFAULTS: Selection = {
  tab: 'brief',
  team: '',
  map: '',
  side: 'attacker',
  category: 'placeable',
  agent: '',
  window: 'all',
}

export function parseHash(hash: string): Selection {
  const [path, query = ''] = hash.replace(/^#\/?/, '').split('?')
  const params = new URLSearchParams(query)
  const tab = TABS.some((t) => t.id === path) ? (path as Tab) : DEFAULTS.tab
  const side = params.get('side') === 'defender' ? 'defender' : 'attacker'
  return {
    tab,
    team: params.get('team') ?? '',
    map: params.get('map') ?? '',
    side,
    category: params.get('category') ?? DEFAULTS.category,
    agent: params.get('agent') ?? '',
    window: params.get('window') ?? 'all',
  }
}

export function toHash(sel: Selection): string {
  const params = new URLSearchParams()
  if (sel.team) params.set('team', sel.team)
  if (sel.map) params.set('map', sel.map)
  params.set('side', sel.side)
  if (sel.tab === 'utility') {
    params.set('category', sel.category)
    if (sel.agent) params.set('agent', sel.agent)
    if (sel.window !== 'all') params.set('window', sel.window)
  }
  return `#/${sel.tab}?${params.toString()}`
}

