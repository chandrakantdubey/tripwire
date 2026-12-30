import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it } from 'vitest'
import App from './App'
import { fixtureApi } from './api/fixtures'
import { AppProvider } from './state'

function mount() {
  return render(
    <AppProvider api={fixtureApi}>
      <App />
    </AppProvider>,
  )
}

describe('fixture mode', () => {
  beforeEach(() => {
    window.location.hash = ''
    HTMLCanvasElement.prototype.getContext = (() => null) as never
  })

  it('shows a brief where every card carries n and a confidence label', async () => {
    mount()
    const cards = await screen.findAllByRole('article')
    expect(cards.length).toBeGreaterThan(0)
    for (const card of cards) {
      expect(within(card).getByText(/n = \d+ rounds/)).toBeInTheDocument()
      expect(within(card).getByText(/confidence/)).toBeInTheDocument()
    }
    expect(screen.getByText('Fixture mode')).toBeInTheDocument()
  })

  it('opens the evidence drawer and its row count matches the zone rate', async () => {
    const user = userEvent.setup()
    mount()
    await user.click(await screen.findByRole('button', { name: 'Utility Map' }))
    const list = await screen.findByRole('heading', { name: 'Top positions' })
    expect(list).toBeInTheDocument()
    const buttons = await screen.findAllByRole('button', { name: 'Show rounds' })
    await user.click(buttons[0])
    const drawer = await screen.findByRole('complementary', { name: 'Evidence' })
    expect(await within(drawer).findByText(/29 rounds/)).toBeInTheDocument()
    expect(within(drawer).getAllByRole('row')).toHaveLength(29 + 1)
  })

  it('shows the Operator profile with buy rates and counts', async () => {
    const user = userEvent.setup()
    mount()
    await user.click(await screen.findByRole('button', { name: 'Operator Profile' }))
    expect(await screen.findByText('Buy rate by round type')).toBeInTheDocument()
    expect(screen.getAllByText(/of \d+ rounds/).length).toBeGreaterThan(3)
  })

  it('shows the self-scout predictability score', async () => {
    const user = userEvent.setup()
    mount()
    await user.click(await screen.findByRole('button', { name: 'Self-Scout' }))
    expect(await screen.findByText('predictability out of 100')).toBeInTheDocument()
  })
})
