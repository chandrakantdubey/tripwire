import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { Context } from './context'
import { parseHash, toHash } from './selection'
import type { Selection } from './selection'
import type { Api, EvidenceSpec } from './types'

export function AppProvider({ api, children }: { api: Api; children: ReactNode }) {
  const [selection, setSelection] = useState<Selection>(() => parseHash(window.location.hash))
  const [evidence, setEvidence] = useState<EvidenceSpec | null>(null)

  useEffect(() => {
    const onHash = () => setSelection(parseHash(window.location.hash))
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  const update = useCallback((patch: Partial<Selection>) => {
    setSelection((current) => {
      const next = { ...current, ...patch }
      const hash = toHash(next)
      if (window.location.hash !== hash) window.history.replaceState(null, '', hash)
      return next
    })
  }, [])

  const value = useMemo(
    () => ({
      api,
      selection,
      update,
      evidence,
      openEvidence: setEvidence,
      closeEvidence: () => setEvidence(null),
    }),
    [api, selection, update, evidence],
  )
  return <Context.Provider value={value}>{children}</Context.Provider>
}
