import { describe, expect, it } from 'vitest'
import { blendCells, heatColor, makeViewport, toCanvas, toWorld } from './map'
import type { Bounds } from '../types'

const wide: Bounds = { min_x: 0, min_y: 0, max_x: 10000, max_y: 5000 }
const tall: Bounds = { min_x: -2000, min_y: -6000, max_x: 2000, max_y: 6000 }

describe('viewport', () => {
  it('puts the lower-left world corner at the bottom left of the canvas', () => {
    const view = makeViewport(wide, 500, 500)
    const [x, y] = toCanvas(wide, view, 0, 0)
    const [x2, y2] = toCanvas(wide, view, 10000, 5000)
    expect(x).toBeLessThan(x2)
    expect(y).toBeGreaterThan(y2)
  })

  it('keeps the aspect ratio on a wide map and a tall map', () => {
    for (const bounds of [wide, tall]) {
      const view = makeViewport(bounds, 500, 500)
      const [ax, ay] = toCanvas(bounds, view, bounds.min_x, bounds.min_y)
      const [bx, by] = toCanvas(bounds, view, bounds.max_x, bounds.max_y)
      const ratio = (bx - ax) / (ay - by)
      const world = (bounds.max_x - bounds.min_x) / (bounds.max_y - bounds.min_y)
      expect(ratio).toBeCloseTo(world, 5)
    }
  })

  it('round-trips world and canvas coordinates', () => {
    const view = makeViewport(tall, 480, 520)
    const [px, py] = toCanvas(tall, view, 700, -1200)
    const [x, y] = toWorld(tall, view, px, py)
    expect(x).toBeCloseTo(700, 4)
    expect(y).toBeCloseTo(-1200, 4)
  })
})

describe('heat', () => {
  it('maps the ends of the ramp to distinct colours', () => {
    expect(heatColor(0)).not.toEqual(heatColor(1))
    expect(heatColor(-5)).toEqual(heatColor(0))
    expect(heatColor(9)).toEqual(heatColor(1))
  })

  it('blends cell counts between two states', () => {
    const from = [{ x: 0, y: 0, count: 10 }]
    const to = [{ x: 300, y: 0, count: 20 }]
    expect(blendCells(from, to, 0)).toEqual([{ x: 0, y: 0, count: 10 }])
    expect(blendCells(from, to, 1)).toEqual([{ x: 300, y: 0, count: 20 }])
    const mid = blendCells(from, to, 0.5)
    expect(mid).toContainEqual({ x: 0, y: 0, count: 5 })
    expect(mid).toContainEqual({ x: 300, y: 0, count: 10 })
  })
})
