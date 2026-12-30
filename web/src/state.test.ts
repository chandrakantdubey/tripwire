import { describe, expect, it } from 'vitest'
import { parseHash, toHash } from './selection'

describe('hash state', () => {
  it('round-trips a utility selection', () => {
    const selection = parseHash('#/utility?team=7&map=m1&side=defender&category=recon&agent=a&window=early')
    expect(selection).toMatchObject({ tab: 'utility', team: '7', map: 'm1', side: 'defender', category: 'recon' })
    expect(parseHash(toHash(selection))).toEqual(selection)
  })

  it('falls back to defaults for unknown values', () => {
    expect(parseHash('#/nowhere?side=sideways')).toMatchObject({ tab: 'brief', side: 'attacker' })
    expect(parseHash('')).toMatchObject({ tab: 'brief', team: '', map: '' })
  })
})
