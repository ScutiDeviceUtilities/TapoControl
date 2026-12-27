import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { hostApi } from './api'
import type { Api } from './api'
import { ApiError, createHost } from './host'
import type { Bridge } from './host'
import methods from './methods.json'

function start() {
  const calls: { id: number; method: string; args: Record<string, unknown> }[] = []
  let reply = (_id: number, _answer: string) => {}, event = (_event: string) => {}
  const bridge: Bridge = {
    call: (id, method, args) => { calls.push({ id, method, args: JSON.parse(args) }) },
    reply: { connect: (handler) => { reply = handler } },
    event: { connect: (handler) => { event = handler } },
  }
  return { host: createHost(bridge), calls, answer: (id: number, value: unknown) => reply(id, JSON.stringify(value)), send: (value: unknown) => event(JSON.stringify(value)) }
}

beforeEach(() => { vi.useFakeTimers() })
afterEach(() => { vi.useRealTimers() })

test('answers reach their own call, also out of order', async () => {
  const { host, calls, answer } = start()
  const first = host.call('state'), second = host.call('settings')
  answer(calls[1]!.id, { ok: 'two' })
  answer(calls[0]!.id, { ok: null })
  answer(99, { ok: 'nobody' })
  expect(await Promise.all([first, second])).toEqual([null, 'two'])
})

test('an error becomes an ApiError with its code', async () => {
  const { host, answer } = start()
  const call = host.call('scan')
  answer(1, { error: { code: 'auth', message: 'Connect first.' } })
  const error = await call.catch((caught: ApiError) => caught) as ApiError
  expect(error).toBeInstanceOf(ApiError)
  expect([error.code, error.message]).toEqual(['auth', 'Connect first.'])
})

test('a call without an answer fails after 30 s, but a file dialog may stay open', async () => {
  const { host, answer } = start()
  const lost = host.call('state').catch((error) => error.code), file = host.call('export_csv')
  await vi.advanceTimersByTimeAsync(3_600_000)
  expect(await lost).toBe('failed')
  answer(2, { ok: { saved: true } })
  expect(await file).toEqual({ saved: true })
})

test('events stop after unsubscribing', () => {
  const { host, send } = start()
  const seen: unknown[] = []
  const stop = host.on('state', (data) => seen.push(data))
  send({ name: 'state', data: 1 })
  send({ name: 'other', data: 2 })
  stop()
  send({ name: 'state', data: 3 })
  expect(seen).toEqual([1])
})

test('every method is sent with exactly the arguments the app knows', () => {
  const { host, calls } = start()
  const { on: _, ...api } = hostApi(host)
  const values: { [name in keyof typeof api]: Parameters<Api[name]> } = {
    getState: [], signIn: ['a', 'b'], scan: [], setPower: ['ip', true], setAllPower: [true], setTimer: ['ip', 1, true], clearTimer: ['ip'],
    rename: ['ip', 'name'], getPower: [1], loadEnergy: [], getEnergy: ['all', []], setPrice: [1], copyCsv: ['all', []], exportCsv: ['all', []],
    getSettings: [], saveSettings: [{ autostart: true, alertWatts: 0, alertMinutes: 0, alertOffline: false }],
    getVersion: [], checkUpdate: [], openRelease: [], getMcp: [], setMcp: [true], setMcpCategory: ['read', true], setMcpTool: ['list_plugs', true], copyMcp: ['claude'], newMcpKey: [],
  }
  for (const [name, args] of Object.entries(values)) (api as Record<string, (...args: unknown[]) => Promise<unknown>>)[name]!(...args).catch(() => {})
  expect(Object.fromEntries(calls.map(({ method, args }) => [method, Object.keys(args)]))).toEqual(methods)
})
