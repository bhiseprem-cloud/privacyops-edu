import { spawn, spawnSync } from 'node:child_process'
import { existsSync, mkdirSync, rmSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const frontendDir = path.dirname(fileURLToPath(import.meta.url))
const rootDir = path.resolve(frontendDir, '../..')
const isWindows = process.platform === 'win32'
const apiPort = process.env.PRIVACYOPS_TEST_API_PORT || '18080'
const localPython = path.join(rootDir, '.venv', isWindows ? 'Scripts/python.exe' : 'bin/python')
const python = existsSync(localPython) ? localPython : process.env.PYTHON || (isWindows ? 'python' : 'python3')
const environment = {
  ...process.env,
  PYTHONPATH: path.join(rootDir, 'backend'),
  DATABASE_URL: 'sqlite:///./.tmp/playwright.sqlite',
  APP_ENV: 'local',
  APP_SECRET: 'playwright-test-secret-only-not-for-deployment-0001',
  COOKIE_SECURE: 'false',
  AI_PROVIDER: 'mock',
}

mkdirSync(path.join(rootDir, '.tmp'), { recursive: true })
const testDatabase = path.resolve(rootDir, '.tmp', 'playwright.sqlite')
if (!testDatabase.startsWith(path.resolve(rootDir, '.tmp') + path.sep)) {
  throw new Error('Refusing to clear a database outside the isolated test directory')
}
rmSync(testDatabase, { force: true })
for (const args of [['-m', 'alembic', 'upgrade', 'head'], ['-m', 'app.seed']]) {
  const result = spawnSync(python, args, { cwd: rootDir, env: environment, stdio: 'inherit' })
  if (result.status !== 0) process.exit(result.status ?? 1)
}

const api = spawn(
  python,
  ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', apiPort],
  { cwd: rootDir, env: environment, stdio: 'inherit' },
)
api.on('exit', (code) => process.exit(code ?? 0))
for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => api.kill(signal))
}
