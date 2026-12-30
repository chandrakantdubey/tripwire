import { useEffect, useRef, useState } from 'react'
import { blendCells, drawHeat, drawLayer, drawOutline, makeViewport, toCanvas, toWorld } from '../render/map'
import type { Bounds, HeatCell, OutlineResponse } from '../types'

interface Marker {
  zone: number
  cx: number
  cy: number
}

interface Props {
  outline: OutlineResponse | null
  bounds: Bounds | null
  heat: HeatCell[]
  heatCellCm: number
  layers?: { cells: HeatCell[]; color: string }[]
  markers?: Marker[]
  selectedZone?: number
  onSelectZone?: (zone: number) => void
  size?: number
  label: string
}

const DURATION_MS = 220

export function MapCanvas({
  outline,
  bounds,
  heat,
  heatCellCm,
  layers = [],
  markers = [],
  selectedZone,
  onSelectZone,
  size = 520,
  label,
}: Props) {
  const ref = useRef<HTMLCanvasElement>(null)
  const shown = useRef<HeatCell[]>([])
  const [frame, setFrame] = useState(0)
  const effective = bounds ?? outline?.bounds ?? null

  useEffect(() => {
    const from = shown.current
    const start = performance.now()
    let raf = 0
    const step = (now: number) => {
      const t = Math.min(1, (now - start) / DURATION_MS)
      shown.current = blendCells(from, heat, t)
      setFrame((n) => n + 1)
      if (t < 1) raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [heat])

  useEffect(() => {
    const canvas = ref.current
    const ctx = canvas?.getContext('2d')
    if (!canvas || !ctx || !effective) return
    const ratio = window.devicePixelRatio || 1
    canvas.width = size * ratio
    canvas.height = size * ratio
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
    ctx.clearRect(0, 0, size, size)
    const view = makeViewport(effective, size, size)
    ctx.fillStyle = '#f6f7f9'
    ctx.fillRect(0, 0, size, size)
    if (outline) drawOutline(ctx, effective, view, outline.cells, outline.cell_cm)
    drawHeat(ctx, effective, view, shown.current, heatCellCm)
    for (const layer of layers) drawLayer(ctx, effective, view, layer.cells, heatCellCm, layer.color)
    for (const spawn of outline?.spawns ?? []) {
      const [x, y] = toCanvas(effective, view, spawn.x, spawn.y)
      ctx.strokeStyle = '#475467'
      ctx.setLineDash([4, 3])
      ctx.strokeRect(x - 9, y - 9, 18, 18)
      ctx.setLineDash([])
      ctx.fillStyle = '#475467'
      ctx.font = '10px system-ui'
      if (size >= 300) ctx.fillText(spawn.side === 'attacker' ? 'Attacker spawn' : 'Defender spawn', x + 12, y + 4)
    }
    for (const m of markers) {
      const [x, y] = toCanvas(effective, view, m.cx, m.cy)
      const active = m.zone === selectedZone
      ctx.beginPath()
      ctx.arc(x, y, active ? 13 : 10, 0, Math.PI * 2)
      ctx.fillStyle = active ? '#101828' : '#ffffff'
      ctx.fill()
      ctx.strokeStyle = '#101828'
      ctx.lineWidth = active ? 2 : 1
      ctx.stroke()
      ctx.fillStyle = active ? '#ffffff' : '#101828'
      ctx.font = 'bold 11px system-ui'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillText(String(m.zone), x, y)
      ctx.textAlign = 'start'
      ctx.textBaseline = 'alphabetic'
    }
  }, [effective, outline, heatCellCm, layers, markers, selectedZone, size, frame])

  const onClick = (event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!effective || !onSelectZone) return
    const rect = event.currentTarget.getBoundingClientRect()
    const view = makeViewport(effective, size, size)
    const px = ((event.clientX - rect.left) / rect.width) * size
    const py = ((event.clientY - rect.top) / rect.height) * size
    const [wx, wy] = toWorld(effective, view, px, py)
    const nearest = markers
      .map((m) => ({ m, d: Math.hypot(m.cx - wx, m.cy - wy) }))
      .sort((a, b) => a.d - b.d)[0]
    if (nearest && nearest.d * view.scale < 24) onSelectZone(nearest.m.zone)
  }

  return (
    <canvas
      ref={ref}
      role="img"
      aria-label={label}
      className="map-canvas"
      style={{ width: size, height: size }}
      onClick={onClick}
    />
  )
}
