import { createContext, useContext } from 'react'
import type { Selection } from './selection'
import type { Api, EvidenceSpec } from './types'

export interface AppContext {
  api: Api
  selection: Selection
  update: (patch: Partial<Selection>) => void
  evidence: EvidenceSpec | null
  openEvidence: (spec: EvidenceSpec) => void
  closeEvidence: () => void
}

export const Context = createContext<AppContext | null>(null)

export function useApp(): AppContext {
  const value = useContext(Context)
  if (!value) throw new Error('useApp must be used inside AppProvider')
  return value
}
