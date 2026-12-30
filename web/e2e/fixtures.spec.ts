import { expect, test } from '@playwright/test'

test.beforeEach(async ({ page }) => {
  await page.goto('/?fixtures=1')
})

test('brief shows cards with counts and confidence', async ({ page }) => {
  const cards = page.getByRole('article')
  await expect(cards.first()).toBeVisible()
  expect(await cards.count()).toBeGreaterThanOrEqual(2)
  await expect(cards.first().getByText(/n = \d+ rounds/)).toBeVisible()
  await expect(cards.first().getByText(/confidence/).first()).toBeVisible()
  await expect(page.getByText('Fixture mode')).toBeVisible()
})

test('utility map evidence rows match the sidebar', async ({ page }) => {
  await page.getByRole('navigation', { name: 'Screens' }).getByRole('button', { name: 'Utility Map' }).click()
  await expect(page.getByRole('heading', { name: 'Top positions' })).toBeVisible()
  await page.getByRole('button', { name: 'Show rounds' }).first().click()
  const drawer = page.getByRole('complementary', { name: 'Evidence' })
  await expect(drawer.getByText(/29 rounds/)).toBeVisible()
  await expect(drawer.getByRole('row')).toHaveCount(30)
  await drawer.getByRole('button', { name: 'Close evidence' }).click()
  await expect(drawer).toBeHidden()
})

test('time window filter changes the time profile', async ({ page }) => {
  await page.getByRole('navigation', { name: 'Screens' }).getByRole('button', { name: 'Utility Map' }).click()
  await page.getByLabel('Time window').selectOption('late')
  await expect(page.getByText('100% (')).toBeVisible()
})

test('operator profile shows buy rate and holder shares', async ({ page }) => {
  await page.getByRole('navigation', { name: 'Screens' }).getByRole('button', { name: 'Operator Profile' }).click()
  await expect(page.getByRole('heading', { name: 'Buy rate by round type' })).toBeVisible()
  await page.getByRole('tab', { name: 'By agent' }).click()
  await expect(page.getByText('agent-a')).toBeVisible()
})

test('self-scout shows predictability and habits', async ({ page }) => {
  await page.getByRole('navigation', { name: 'Screens' }).getByRole('button', { name: 'Self-Scout' }).click()
  await expect(page.getByText('predictability out of 100')).toBeVisible()
  await expect(page.getByRole('article')).toHaveCount(3)
})

test('print layout fits one A4 page for the brief', async ({ page }) => {
  await page.emulateMedia({ media: 'print' })
  await expect(page.getByRole('article').first()).toBeVisible()
  await expect(page.getByRole('navigation', { name: 'Screens' })).toBeHidden()
  const pdf = await page.pdf({ format: 'A4' })
  const pages = (pdf.toString('latin1').match(/\/Type\s*\/Page[^s]/g) ?? []).length
  expect(pages).toBe(1)
})
