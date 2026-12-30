export const WINDOWS: Record<string, { label: string; from: number; to?: number }> = {
  all: { label: 'Whole round', from: 0 },
  early: { label: '0 to 20 s', from: 0, to: 20 },
  mid: { label: '20 to 40 s', from: 20, to: 40 },
  late: { label: '40 s and later', from: 40 },
}
