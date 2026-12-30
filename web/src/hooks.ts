import { useCallback, useEffect, useEffectEvent, useState } from 'react'

export interface Remote<T> {
  data: T | null
  error: Error | null
  loading: boolean
  reload: () => void
}

interface Result<T> {
  key: string
  data: T | null
  error: Error | null
  last: T | null
}

export function useRemote<T>(load: (() => Promise<T>) | null, deps: unknown[]): Remote<T> {
  const [tick, setTick] = useState(0)
  const [result, setResult] = useState<Result<T> | null>(null)
  const key = `${JSON.stringify(deps)}:${tick}`
  const enabled = load !== null
  const run = useEffectEvent(() => load?.())

  useEffect(() => {
    const promise = run()
    if (!promise) return
    let cancelled = false
    promise
      .then((data) => {
        if (!cancelled) setResult({ key, data, error: null, last: data })
      })
      .catch((error: Error) => {
        if (!cancelled) setResult((prev) => ({ key, data: null, error, last: prev?.last ?? null }))
      })
    return () => {
      cancelled = true
    }
  }, [key])

  const reload = useCallback(() => setTick((n) => n + 1), [])
  const current = result?.key === key ? result : null
  return {
    data: current ? current.data : enabled ? (result?.last ?? null) : null,
    error: current?.error ?? null,
    loading: enabled && current === null,
    reload,
  }
}
