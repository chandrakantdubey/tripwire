import type { Bounds, HeatCell } from '../types'

export interface Viewport {
  scale: number
  offsetX: number
  offsetY: number
  height: number
}

export const PADDING = 12

export function makeViewport(bounds: Bounds, width: number, height: number): Viewport {
  const spanX = bounds.max_x - bounds.min_x
  const spanY = bounds.max_y - bounds.min_y
  const scale = Math.min((width - 2 * PADDING) / spanX, (height - 2 * PADDING) / spanY)
  return {
    scale,
    offsetX: (width - spanX * scale) / 2,
    offsetY: (height - spanY * scale) / 2,
    height,
  }
}

export function toCanvas(bounds: Bounds, view: Viewport, x: number, y: number): [number, number] {
  return [
    view.offsetX + (x - bounds.min_x) * view.scale,
    view.height - (view.offsetY + (y - bounds.min_y) * view.scale),
  ]
}

export function toWorld(bounds: Bounds, view: Viewport, px: number, py: number): [number, number] {
  return [
    (px - view.offsetX) / view.scale + bounds.min_x,
    (view.height - py - view.offsetY) / view.scale + bounds.min_y,
  ]
}

const RAMP: [number, number, number][] = [
  [253, 224, 140],
  [245, 158, 66],
  [214, 69, 65],
  [120, 28, 80],
]

export function heatColor(t: number): string {
  const clamped = Math.min(1, Math.max(0, t))
  const position = clamped * (RAMP.length - 1)
  const i = Math.min(RAMP.length - 2, Math.floor(position))
  const f = position - i
  const [r, g, b] = RAMP[i].map((c, k) => Math.round(c + (RAMP[i + 1][k] - c) * f))
  return `rgb(${r}, ${g}, ${b})`
}

export function drawOutline(
  ctx: CanvasRenderingContext2D,
  bounds: Bounds,
  view: Viewport,
  cells: HeatCell[],
  cellCm: number,
): void {
  ctx.fillStyle = '#e4e7ec'
  for (const cell of cells) {
    const [x, y] = toCanvas(bounds, view, cell.x, cell.y + cellCm)
    ctx.fillRect(x, y, cellCm * view.scale + 0.5, cellCm * view.scale + 0.5)
  }
}

export function drawHeat(
  ctx: CanvasRenderingContext2D,
  bounds: Bounds,
  view: Viewport,
  cells: HeatCell[],
  cellCm: number,
): void {
  const max = cells.reduce((m, c) => Math.max(m, c.count), 0)
  if (max === 0) return
  for (const cell of cells) {
    const t = Math.sqrt(cell.count / max)
    const [x, y] = toCanvas(bounds, view, cell.x, cell.y + cellCm)
    ctx.globalAlpha = 0.25 + 0.7 * t
    ctx.fillStyle = heatColor(t)
    ctx.fillRect(x, y, cellCm * view.scale + 0.5, cellCm * view.scale + 0.5)
  }
  ctx.globalAlpha = 1
}

export function blendCells(from: HeatCell[], to: HeatCell[], t: number): HeatCell[] {
  const key = (c: HeatCell) => `${c.x}:${c.y}`
  const start = new Map(from.map((c) => [key(c), c.count]))
  const end = new Map(to.map((c) => [key(c), c.count]))
  const keys = new Set([...start.keys(), ...end.keys()])
  const out: HeatCell[] = []
  for (const k of keys) {
    const count = (start.get(k) ?? 0) * (1 - t) + (end.get(k) ?? 0) * t
    if (count > 0.01) {
      const [x, y] = k.split(':').map(Number)
      out.push({ x, y, count })
    }
  }
  return out
}

export function drawLayer(
  ctx: CanvasRenderingContext2D,
  bounds: Bounds,
  view: Viewport,
  cells: HeatCell[],
  cellCm: number,
  color: string,
): void {
  const max = cells.reduce((m, c) => Math.max(m, c.count), 0)
  if (max === 0) return
  ctx.fillStyle = color
  for (const cell of cells) {
    const [x, y] = toCanvas(bounds, view, cell.x, cell.y + cellCm)
    ctx.globalAlpha = 0.35 + 0.55 * (cell.count / max)
    ctx.fillRect(x, y, cellCm * view.scale + 0.5, cellCm * view.scale + 0.5)
  }
  ctx.globalAlpha = 1
}
