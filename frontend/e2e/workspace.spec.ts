import { expect, test } from '@playwright/test'

test('demo workspace chat, memory, business, and usage pages work', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Luna AI').first()).toBeVisible()
  await expect(page.getByText('Demo Mode is active')).toBeVisible()

  await page.getByPlaceholder('Message Luna. Try /help in Demo Mode.').fill('Phase 2 browser check')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.getByText('This reply is simulated locally')).toBeVisible({ timeout: 15000 })

  await page.getByRole('link', { name: 'Memory' }).click()
  await expect(page.getByRole('heading', { name: 'Memory' })).toBeVisible()

  await page.getByRole('link', { name: 'Business' }).click()
  await expect(page.getByRole('heading', { name: 'Business', exact: true })).toBeVisible()
  await expect(page.getByLabel('Currency')).toBeVisible()

  await page.getByRole('link', { name: 'Usage' }).click()
  await expect(page.getByRole('heading', { name: 'API usage and cost' })).toBeVisible()

  await page.getByRole('link', { name: 'Agents' }).click()
  await expect(page.getByRole('heading', { name: 'Controlled agents' })).toBeVisible()
})
