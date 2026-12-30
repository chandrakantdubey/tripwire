import type { BriefResponse } from './types'

const WIDTH = 1240
const HEIGHT = 1754
const MARGIN = 80

function wrap(ctx: CanvasRenderingContext2D, text: string, width: number): string[] {
  const lines: string[] = []
  let line = ''
  for (const word of text.split(' ')) {
    const attempt = line ? `${line} ${word}` : word
    if (ctx.measureText(attempt).width > width && line) {
      lines.push(line)
      line = word
    } else {
      line = attempt
    }
  }
  if (line) lines.push(line)
  return lines
}

export function renderBrief(canvas: HTMLCanvasElement, brief: BriefResponse): void {
  canvas.width = WIDTH
  canvas.height = HEIGHT
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, WIDTH, HEIGHT)
  ctx.fillStyle = '#101828'
  ctx.font = 'bold 44px system-ui'
  ctx.fillText(`${brief.team} on ${brief.map}, ${brief.side}`, MARGIN, MARGIN + 30)
  let y = MARGIN + 100
  for (const card of brief.cards) {
    ctx.font = '28px system-ui'
    ctx.fillStyle = '#101828'
    for (const line of wrap(ctx, card.sentence, WIDTH - 2 * MARGIN)) {
      ctx.fillText(line, MARGIN, y)
      y += 38
    }
    ctx.font = '22px system-ui'
    ctx.fillStyle = '#475467'
    ctx.fillText(
      `${card.confidence} confidence. ${card.n_rounds} rounds, ${card.n_matches} matches, ${card.n_events} events.`,
      MARGIN,
      y,
    )
    y += 34
    if (card.response) {
      for (const line of wrap(ctx, `${card.response.label}: ${card.response.text}`, WIDTH - 2 * MARGIN)) {
        ctx.fillText(line, MARGIN, y)
        y += 30
      }
    }
    y += 40
  }
  ctx.font = '20px system-ui'
  ctx.fillStyle = '#667085'
  ctx.fillText('Match data provided by GRID. Not endorsed by Riot Games.', MARGIN, HEIGHT - MARGIN)
}

export function exportBriefPng(brief: BriefResponse): void {
  const canvas = document.createElement('canvas')
  renderBrief(canvas, brief)
  const link = document.createElement('a')
  link.download = `tripwire-${brief.team}-${brief.map}-${brief.side}.png`.replace(/\s+/g, '-')
  link.href = canvas.toDataURL('image/png')
  link.click()
}
