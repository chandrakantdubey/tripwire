import { percent } from '../format'
import type { Confidence, Rate } from '../types'

export function ConfidenceChip({ level }: { level: Confidence }) {
  return <span className={`chip chip-${level}`}>{level} confidence</span>
}

export function RateStat({ label, rate, unit = 'rounds' }: { label: string; rate: Rate; unit?: string }) {
  return (
    <div className="stat">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{percent(rate.value)}</div>
      <div className="stat-n">
        {rate.successes} of {rate.total} {unit}
      </div>
      <div className="stat-ci">
        95% interval {percent(rate.ci_low)} to {percent(rate.ci_high)}
      </div>
      <ConfidenceChip level={rate.confidence} />
    </div>
  )
}

export function Counts({ n_rounds, n_matches, n_events }: { n_rounds: number; n_matches: number; n_events: number }) {
  return (
    <p className="counts">
      {n_rounds} rounds, {n_matches} matches, {n_events} events
    </p>
  )
}

export function Loading({ what }: { what: string }) {
  return (
    <p className="state" role="status">
      Loading {what}
    </p>
  )
}

export function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return (
    <div className="state state-error" role="alert">
      <p>Could not load data: {error.message}</p>
      {onRetry && <button onClick={onRetry}>Try again</button>}
    </div>
  )
}

export function EmptyState({ message }: { message: string }) {
  return <p className="state">{message}</p>
}

export function PrecisionBadge({ label }: { label: string }) {
  const text =
    label === '1 Hz'
      ? 'Position precision: 1 sample per second'
      : label === '5 Hz'
        ? 'Position precision: 5 samples per second'
        : label === 'mixed'
          ? 'Position precision: mixed 1 and 5 samples per second'
          : 'Position precision unknown'
  return <span className="chip chip-neutral">{text}</span>
}
