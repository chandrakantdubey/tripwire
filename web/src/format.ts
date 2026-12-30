export function percent(value: number | null): string {
  return value === null ? 'n/a' : `${Math.round(value * 100)}%`
}
