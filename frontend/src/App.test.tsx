import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import App from './App'

function response(payload: unknown) {
  return { ok: true, status: 200, json: async () => payload }
}

function mockWorkspace(role: string) {
  vi.stubGlobal(
    'fetch',
    vi.fn((input: string | URL | Request) => {
      const url = String(input)
      if (url.endsWith('/api/auth/me')) return Promise.reject(new Error('No active session'))
      if (url.endsWith('/api/auth/login')) {
        return response({
          id: 1,
          email: 'test@example.test',
          display_name: 'Test User',
          role,
        })
      }
      if (url.endsWith('/api/dashboard')) {
        return response({ systems: 2, activities: 4, open_requests: 1, assessments: 3, ruleset: 'test-v1' })
      }
      if (url.endsWith('/api/activities')) return response([])
      return response([])
    }),
  )
}

async function signIn(role: string) {
  mockWorkspace(role)
  render(<App />)
  await screen.findByRole('heading', { name: 'Sign in to your workspace' })
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'test@example.test' } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'local-test-password' } })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('heading', { name: 'Overview' })
  await screen.findByRole('button', { name: 'Open inventory →' })
}

describe('PrivacyOps Edu workspace', () => {
  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('shows the sign-in form when no session exists', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))
    render(<App />)
    expect(await screen.findByRole('heading', { name: 'Sign in to your workspace' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeTruthy()
  })

  it('takes an administrator from the dashboard to the activity inventory', async () => {
    await signIn('administrator')
    fireEvent.click(await screen.findByRole('button', { name: 'Open inventory →' }))
    await screen.findByRole('heading', { name: 'Inventory' })
    expect(await screen.findByText('No activities yet')).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Add a processing activity' })).toBeTruthy()
  })

  it('keeps activity creation hidden from reviewers', async () => {
    await signIn('reviewer')
    fireEvent.click(screen.getByRole('button', { name: 'Inventory' }))
    await screen.findByRole('heading', { name: 'Inventory' })
    expect(await screen.findByText('No activities yet')).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'Add a processing activity' })).toBeNull()
    expect(screen.queryByRole('button', { name: '+ Add activity' })).toBeNull()
  })

  it('shows records officers only the actions their role can use', async () => {
    await signIn('records_officer')
    fireEvent.click(screen.getByRole('button', { name: 'Inventory' }))
    await screen.findByRole('heading', { name: 'Inventory' })
    expect(screen.getByRole('heading', { name: 'Add a processing activity' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Assess →' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Notices' }))
    await screen.findByRole('heading', { name: 'Notices' })
    expect(screen.getByRole('heading', { name: 'Versioned privacy notices' })).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'Publish a notice version' })).toBeNull()
  })

  it('waits for assessment data instead of rendering the previous page records', async () => {
    let finishAssessmentLoad: ((value: ReturnType<typeof response>) => void) | undefined
    vi.stubGlobal(
      'fetch',
      vi.fn((input: string | URL | Request, init?: RequestInit) => {
        const url = String(input)
        if (url.endsWith('/api/auth/me')) return Promise.reject(new Error('No active session'))
        if (url.endsWith('/api/auth/login')) {
          return response({
            id: 1,
            email: 'test@example.test',
            display_name: 'Test User',
            role: 'administrator',
          })
        }
        if (url.endsWith('/api/dashboard')) return response({ systems: 1, activities: 1 })
        if (url.endsWith('/api/activities')) {
          return response([{ id: 1, name: 'Test activity', purpose: 'Synthetic test' }])
        }
        if (url.endsWith('/api/assessments') && init?.method === 'POST') {
          return response({ id: 1 })
        }
        if (url.endsWith('/api/assessments')) {
          return new Promise((resolve) => {
            finishAssessmentLoad = resolve
          })
        }
        return response([])
      }),
    )

    render(<App />)
    await screen.findByRole('heading', { name: 'Sign in to your workspace' })
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'test@example.test' } })
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'local-test-password' } })
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
    await screen.findByRole('heading', { name: 'Overview' })

    fireEvent.click(screen.getByRole('button', { name: 'Inventory' }))
    await screen.findByRole('heading', { name: 'Inventory' })
    fireEvent.click(await screen.findByRole('button', { name: 'Assess →' }))
    expect(await screen.findByText('Loading workspace…')).toBeTruthy()
    await waitFor(() => expect(finishAssessmentLoad).toBeDefined())
    finishAssessmentLoad?.(
      response([
        {
          id: 1,
          ruleset_version: 'test-v1',
          evaluated_at: new Date().toISOString(),
          results: [{ rule_id: 'INV-001', status: 'NOT_APPLICABLE' }],
        },
      ]),
    )

    expect(await screen.findByText('Assessment #1')).toBeTruthy()
    expect(screen.getByText('INV-001: NOT_APPLICABLE')).toBeTruthy()
  })

  it('loads the persisted risk history and exposes the explained assessment form', async () => {
    await signIn('privacy_officer')
    vi.mocked(fetch).mockImplementation(async (input: string | URL | Request) => {
      const url = String(input)
      if (url.endsWith('/api/activities')) return response([{ id: 9, name: 'Synthetic LMS use' }]) as Response
      if (url.endsWith('/api/risks/assessments')) return response([{
        id: 2, activity_id: 9, methodology_version: 'privacyops-risk-v1', score: 42,
        category: 'MODERATE', confidence: 'HIGH', evaluated_by: 'privacy@example.test',
        evaluated_at: new Date().toISOString(), factors: [{ factor: 'data_sensitivity', contribution_points: 15, weight_percent: 25, rating_0_to_5: 3 }],
        limitations: ['Project-defined heuristic.'],
      }, {
        id: 1, activity_id: 9, methodology_version: 'privacyops-risk-v1', score: 50,
        category: 'HIGH', confidence: 'MEDIUM', evaluated_by: 'privacy@example.test',
        evaluated_at: new Date(Date.now() - 86400000).toISOString(), factors: [], limitations: [],
      }]) as Response
      if (url.endsWith('/api/risks/methodology')) return response({ version: 'privacyops-risk-v1', warning: 'Not legal advice.' }) as Response
      return response([]) as Response
    })
    fireEvent.click(screen.getByRole('button', { name: 'Privacy risk' }))
    await screen.findByRole('heading', { name: 'Privacy risk' })
    expect(await screen.findByText('Activity #9 · MODERATE risk · 42/100')).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Create a historical risk assessment' })).toBeTruthy()
    expect(screen.getByRole('option', { name: 'Synthetic LMS use' })).toBeTruthy()
    expect(screen.getByRole('img', { name: /risk scores from oldest to newest/i })).toBeTruthy()
  })

  it('renders backend data-flow edges and highlights external and incomplete mappings', async () => {
    await signIn('administrator')
    vi.mocked(fetch).mockImplementation(async (input: string | URL | Request) => {
      const url = String(input)
      if (url.endsWith('/api/data-flows')) return response([{
        id: 4, source_system_id: 1, source_system: 'Synthetic ERP', destination_system_id: 2,
        destination_system: 'Cloud LMS', activity_id: 6, activity_name: 'Classroom access',
        data_categories: ['student identifier'], purpose: 'Course access', recipient: 'Cloud LMS provider',
        safeguards: '', is_external: true, missing_fields: ['safeguards'], is_complete: false,
      }]) as Response
      if (url.endsWith('/api/systems')) return response([
        { id: 1, name: 'Synthetic ERP' }, { id: 2, name: 'Cloud LMS' },
      ]) as Response
      if (url.endsWith('/api/activities')) return response([{ id: 6, name: 'Classroom access' }]) as Response
      return response([]) as Response
    })
    fireEvent.click(screen.getByRole('button', { name: 'Data flows' }))
    await screen.findByRole('heading', { name: 'Data flows' })
    expect(await screen.findByText('External sharing')).toBeTruthy()
    expect(screen.getByText('Incomplete mapping: safeguards')).toBeTruthy()
    expect(screen.getByRole('img', { name: 'Synthetic ERP sends data to Cloud LMS' })).toBeTruthy()
  })

  it('loads the remediation queue and exposes evidence and approval workflow controls', async () => {
    await signIn('administrator')
    vi.mocked(fetch).mockImplementation(async (input: string | URL | Request) => {
      const url = String(input)
      if (url.endsWith('/api/remediation/tasks')) return response([{
        id: 11, title: 'Review retention setting', description: 'Confirm the synthetic control.',
        status: 'IN_PROGRESS', priority: 'HIGH', assignee: 'records@example.test',
        due_date: '2027-06-01', created_at: new Date().toISOString(), evidence_count: 0,
        evidence: [], history: [],
      }]) as Response
      if (url.endsWith('/api/assessments')) return response([{ id: 3, ruleset_version: 'test-v1' }]) as Response
      return response([]) as Response
    })
    fireEvent.click(screen.getByRole('button', { name: 'Remediation' }))
    await screen.findByRole('heading', { name: 'Remediation' })
    expect(await screen.findByRole('heading', { name: 'Review retention setting' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Submit for review' })).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Create a remediation task' })).toBeTruthy()
    expect(screen.getByRole('option', { name: 'Assessment #3 · test-v1' })).toBeTruthy()
  })
})
