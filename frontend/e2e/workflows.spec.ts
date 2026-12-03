import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

async function signIn(page: import('@playwright/test').Page) {
  await page.goto('/')
  await page.getByRole('heading', { name: 'Sign in to your workspace' }).waitFor()
  await page.getByLabel('Email').fill('admin@example.test')
  await page.getByLabel('Password').fill('LocalDemoOnly123!')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: 'Overview' })).toBeVisible()
  await expect(page.getByText('Retention configured')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Assessment findings' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Recent audit events' })).toBeVisible()
}

async function expectAccessible(page: import('@playwright/test').Page) {
  const result = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze()
  const failures = result.violations.flatMap((violation) =>
    violation.nodes.map((node) => `${violation.id} ${node.target.join(' ')}: ${node.any[0]?.message}`),
  )
  expect(failures, failures.join('\n')).toEqual([])
}

test('administrator completes inventory, withdrawal propagation, rights, and document review', async ({ page }) => {
  const browserErrors: string[] = []
  page.on('pageerror', (error) => browserErrors.push(error.message))
  await signIn(page)

  await expectAccessible(page)

  const suffix = Date.now().toString().slice(-7)
  const purpose = `Manage E2E attendance ${suffix}`
  await page.getByRole('button', { name: 'Inventory', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Add a processing activity' })).toBeVisible()
  await expectAccessible(page)
  await page.getByLabel('Activity name').fill(`E2E attendance ${suffix}`)
  await page.getByLabel('Purpose', { exact: true }).fill(purpose)
  await page.getByLabel('Data categories').fill('attendance record')
  await page.getByLabel('People represented').fill('students')
  await page.getByLabel('Collection sources').fill('classroom register')
  await page.getByLabel('Recipients / processors').fill('E2E Campus SIS')
  await page.getByLabel('Transfer locations').fill('India')
  await page.getByLabel('Retention trigger').fill('End of academic year')
  await page.getByLabel('Deletion method').fill('Scheduled purge')
  await page.getByRole('checkbox', { name: 'May include children’s data' }).check()
  await page.getByRole('button', { name: 'Save activity' }).click()
  await expect(page.getByText(`E2E attendance ${suffix}`, { exact: true })).toBeVisible()

  await page.getByRole('button', { name: 'Consent', exact: true }).click()
  await page.getByLabel('Synthetic subject').fill(`SYNTH-E2E-${suffix}`)
  await page.getByLabel('Purpose', { exact: true }).fill(purpose)
  await page.getByLabel('Event').selectOption('WITHDRAW')
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  const target = page.locator('.propagation-row').filter({ hasText: 'E2E Campus SIS' })
  await expect(target).toContainText('PENDING')
  await target.getByRole('button', { name: 'Mark delivered' }).click()
  await expect(page.locator('.consent-event').filter({ hasText: `SYNTH-E2E-${suffix}` })).toContainText('COMPLETED')

  await page.getByRole('button', { name: 'Rights requests', exact: true }).click()
  await page.getByLabel('Synthetic subject').fill(`SYNTH-E2E-${suffix}`)
  await page.getByLabel('Request type').selectOption('ACCESS')
  await page.getByLabel('Request details').fill('Synthetic browser workflow request')
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  const requestCard = page.locator('.request-card').filter({ hasText: `SYNTH-E2E-${suffix}` })
  await expect(requestCard).toBeVisible()
  const action = requestCard.locator('.action-form')
  await action.getByLabel('Action type').selectOption('VERIFY')
  await action.getByLabel('Action value').fill('VERIFIED')
  await action.getByLabel('Action note', { exact: true }).fill('Synthetic identity verified')
  await action.getByRole('button', { name: 'Save action' }).click()
  await expect(requestCard).toContainText('verification: VERIFIED')
  await action.getByLabel('Action type').selectOption('DECISION')
  await action.getByLabel('Action value').fill('Synthetic request fulfilled')
  await action.getByLabel('Action note', { exact: true }).fill('Completed against synthetic records')
  await action.getByRole('button', { name: 'Save action' }).click()
  await expect(requestCard).toContainText('RESOLVED')

  await page.getByRole('button', { name: 'Document review', exact: true }).click()
  await page.getByLabel('Document file').setInputFiles({
    name: 'synthetic-policy.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('Purpose: administer synthetic course registration. Retain records for 90 days.'),
  })
  await page.getByRole('button', { name: 'Extract and add to review queue' }).click()
  await expect(page.getByRole('heading', { name: 'synthetic-policy.txt' })).toBeVisible()
  await page.getByLabel('Review status').selectOption('ACCEPTED')
  await page.getByLabel('Reviewer note').fill('Synthetic browser review')
  await page.getByRole('button', { name: 'Save review decisions' }).click()
  await expect(page.getByRole('status')).toContainText('Reviewer decisions saved')
  await expectAccessible(page)

  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByRole('button', { name: 'Open navigation' }).click()
  await expect(page.getByRole('button', { name: 'Open navigation' })).toHaveAttribute('aria-expanded', 'true')
  await page.getByRole('button', { name: 'Inventory', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Inventory' })).toBeVisible()
  await expectAccessible(page)
  expect(browserErrors).toEqual([])
})

test('data principal is denied internal workflow navigation and retains labeled request access', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel('Email').fill('principal@example.test')
  await page.getByLabel('Password').fill('LocalDemoOnly123!')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: 'Overview' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Inventory', exact: true })).toHaveCount(0)
  await page.getByRole('button', { name: 'Rights requests', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Submit a synthetic request' })).toBeVisible()
  await expectAccessible(page)
})

test('administrator maps flows, scores risk, and completes separate remediation review', async ({ page, browser }) => {
  const browserErrors: string[] = []
  page.on('pageerror', (error) => browserErrors.push(error.message))
  await signIn(page)

  await page.getByRole('button', { name: 'Data flows', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Directed system transfers' })).toBeVisible()
  await expect(page.getByText('External sharing').first()).toBeVisible()
  await expectAccessible(page)

  await page.getByRole('button', { name: 'Privacy risk', exact: true }).click()
  await page.getByLabel('Processing activity').selectOption({ label: 'Learning management' })
  await page.getByLabel('Estimated affected people').fill('250')
  await page.getByLabel('Access control maturity (0–5)').selectOption('4')
  await page.getByLabel('Encryption at rest').selectOption('true')
  await page.getByLabel('Sharing arrangement risk (0–5)').selectOption('1')
  await page.getByLabel('Incident history (0–5)').selectOption('0')
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  await expect(page.locator('.rule').filter({ hasText: /Activity #\d+ · .* risk · \d+\/100/ }).first()).toBeVisible()
  await expectAccessible(page)

  const suffix = Date.now().toString().slice(-7)
  const title = `E2E remediation ${suffix}`
  await page.getByRole('button', { name: 'Remediation', exact: true }).click()
  const createTaskForm = page.locator('form.form-panel').filter({ has: page.getByRole('heading', { name: 'Create a remediation task' }) })
  await createTaskForm.getByLabel('Task title').fill(title)
  await createTaskForm.getByLabel('Assignee', { exact: true }).fill('records@example.test')
  await createTaskForm.getByLabel('Due date', { exact: true }).fill('2027-06-01')
  await createTaskForm.getByLabel('Priority').selectOption('HIGH')
  await createTaskForm.getByRole('button', { name: 'Create task', exact: true }).click()
  const task = page.locator('.request-card').filter({ hasText: title })
  await expect(task).toBeVisible()
  await task.getByRole('button', { name: 'Start work' }).click()
  await task.getByLabel('Evidence file').setInputFiles({
    name: 'synthetic-remediation.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('Synthetic safeguard enabled and reviewed.'),
  })
  await task.getByRole('button', { name: 'Upload evidence' }).click()
  await expect(task).toContainText('Evidence files: 1')
  await task.getByRole('button', { name: 'Submit for review' }).click()
  await expect(task.getByText('PENDING_REVIEW · HIGH')).toBeVisible()

  const reviewerContext = await browser.newContext()
  const reviewerPage = await reviewerContext.newPage()
  reviewerPage.on('pageerror', (error) => browserErrors.push(error.message))
  await reviewerPage.goto('/')
  await reviewerPage.getByLabel('Email').fill('reviewer@example.test')
  await reviewerPage.getByLabel('Password').fill('LocalDemoOnly123!')
  await reviewerPage.getByRole('button', { name: 'Sign in' }).click()
  await expect(reviewerPage.getByRole('heading', { name: 'Overview' })).toBeVisible()
  await reviewerPage.getByRole('button', { name: 'Remediation', exact: true }).click()
  const reviewTask = reviewerPage.locator('.request-card').filter({ hasText: title })
  await expect(reviewTask).toBeVisible()
  await reviewTask.getByLabel('Reviewer comment').fill('Synthetic evidence verified by a separate reviewer.')
  await reviewTask.getByRole('button', { name: 'Approve evidence' }).click()
  await expect(reviewTask.getByText('APPROVED · HIGH')).toBeVisible()
  await expectAccessible(reviewerPage)
  await reviewerContext.close()

  await page.reload()
  await page.getByRole('button', { name: 'Remediation', exact: true }).click()
  const approvedTask = page.locator('.request-card').filter({ hasText: title })
  await expect(approvedTask.getByRole('button', { name: 'Close approved task' })).toBeVisible()
  await approvedTask.getByRole('button', { name: 'Close approved task' }).click()
  await expect(approvedTask.getByText('CLOSED · HIGH')).toBeVisible()
  expect(browserErrors).toEqual([])
})
