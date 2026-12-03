import { defineConfig, devices } from '@playwright/test'

const apiPort = process.env.PRIVACYOPS_TEST_API_PORT || '18080'
const webPort = process.env.PRIVACYOPS_TEST_WEB_PORT || '15173'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  retries: 0,
  reporter: 'list',
  use: {
    baseURL: `http://127.0.0.1:${webPort}`,
    trace: 'retain-on-failure',
    ...devices['Desktop Chrome'],
  },
  webServer: [
    {
      command: 'node e2e/start-api.mjs',
      url: `http://127.0.0.1:${apiPort}/api/health`,
      env: {
        PRIVACYOPS_TEST_API_PORT: apiPort,
        CORS_ORIGINS: `http://127.0.0.1:${webPort}`,
      },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: `npm run dev -- --host 127.0.0.1 --port ${webPort}`,
      url: `http://127.0.0.1:${webPort}`,
      env: { VITE_API_URL: `http://127.0.0.1:${apiPort}` },
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
})
