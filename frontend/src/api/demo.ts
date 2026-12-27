import type { Api, AppState, EnergyRange, EnergyView, Events, Hours, Mcp, Plug, PowerLine, PowerView, Settings } from './api'
import { ApiError } from './host'

export type DemoCase = 'plugs' | 'signed-out' | 'empty' | 'offline'

const NAMES = ['Desk', 'Washing machine', 'Coffee corner', 'Freezer in the garage']
const USUAL = [85, 420, 12, 60]
const wave = (n: number, seed: number) => 1 + .25 * Math.sin(n / 7 + seed) + ((n * 13 + seed * 7) % 10) / 60
const pad = (n: number) => String(n).padStart(2, '0')
const seconds = () => Date.now() / 1000

function samplePlugs(online: boolean): Plug[] {
  return NAMES.map((name, n) => ({
    ip: `192.0.2.${n + 10}`, name, model: 'P110', online: online && n !== 2, on: online && n !== 2 && n !== 1,
    watts: !online || n === 2 ? null : n === 1 ? 0 : USUAL[n], pending: false, todayWh: online ? [420, 1310, 0, 960][n] : null,
    timer: online && n === 0 ? { at: seconds() + 1500, on: false } : null, color: n,
  }))
}

function samplePower(plugs: Plug[], hours: Hours): PowerView {
  const span = hours * 3600 || 600, interval = hours ? 300 : 5, now = seconds()
  const count = hours ? 288 : 120
  const lines: PowerLine[] = plugs.map((plug) => {
    const at = (n: number): [number, number] => [now - (count - 1 - n) * interval, USUAL[plug.color] * wave(n, plug.color)]
    const all = Array.from({ length: count }, (_, n) => at(n))
    const gap = (n: number) => plug.color === 0 && n > count * .55 && n < count * .65
    return {
      id: plug.ip, name: plug.name, color: plug.color,
      points: all.filter((_, n) => !gap(n)), estimates: all.filter((_, n) => gap(n)),
      forecast: plug.on ? Array.from({ length: 12 }, (_, n) => [now + span / 48 * (n + 1), USUAL[plug.color] * wave(count + n, plug.color)]) : [],
    }
  })
  const sum = (pick: (line: PowerLine) => [number, number][]) => pick(lines[0]).map(([t], n): [number, number] => [t, lines.reduce((total, line) => total + (pick(line)[n]?.[1] ?? 0), 0)])
  const overall: PowerLine[] = lines.length ? [{ id: 'overall', name: 'Overall', color: null, points: sum((line) => line.points), estimates: [], forecast: sum((line) => line.forecast) }] : []
  return { lines: [...overall, ...lines], span, interval, note: '' }
}

function keysOf(range: EnergyRange): { kind: EnergyView['kind']; keys: string[]; known: number } {
  const now = new Date()
  if (range === 'hours') {
    const keys = Array.from({ length: now.getHours() + 1 }, (_, n) => `${pad(n)}:00`)
    return { kind: 'hour', keys, known: keys.length }
  }
  const day = (n: number) => { const date = new Date(now.getFullYear(), now.getMonth(), now.getDate() + n); return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` }
  const month = (n: number) => { const date = new Date(now.getFullYear(), now.getMonth() + n, 1); return `${date.getFullYear()}-${pad(date.getMonth() + 1)}` }
  if (range === 'quarter') return { kind: 'day', keys: Array.from({ length: 72 }, (_, n) => day(n - 64)), known: 65 }
  const known = range === 'year' ? 12 : 20
  return { kind: 'month', keys: Array.from({ length: known + 3 }, (_, n) => month(n - known + 1)), known }
}

const sampleMcp = (): Mcp => ({
  enabled: false, running: false, error: '', url: 'http://127.0.0.1:26513/mcp',
  categories: [
    { id: 'read', title: 'Read', hint: 'See plugs, use and settings. Changes nothing.', on: true, tools: [{ name: 'list_plugs', title: 'List plugs', on: true }, { name: 'get_energy', title: 'Energy used', on: true }] },
    { id: 'power', title: 'Switch power', hint: 'Turn plugs on and off.', on: false, tools: [{ name: 'set_plug_power', title: 'Switch one plug', on: true }, { name: 'set_all_plugs_power', title: 'Switch all plugs', on: false }] },
    { id: 'timers', title: 'Timers', hint: 'Let a plug switch itself later.', on: false, tools: [{ name: 'set_plug_timer', title: 'Set a timer', on: true }, { name: 'clear_plug_timer', title: 'Clear a timer', on: true }] },
  ],
})

/** Sample data for `pnpm dev`. `?demo=signed-out`, `empty` or `offline` shows the other states. */
export function demoApi(delay = 250, sample = (new URLSearchParams(location.search).get('demo') ?? 'plugs') as DemoCase): Api {
  const handlers = { state: new Set<(data: AppState) => void>(), energy: new Set<(data: null) => void>(), mcp: new Set<(data: Mcp) => void>() }
  const signedIn = sample !== 'signed-out'
  let state: AppState = {
    email: signedIn ? 'demo@example.com' : '', signedIn, signingIn: false,
    message: signedIn ? '' : 'Connect your plugs with the email and password of your Tapo app.', scanning: false,
    plugs: sample === 'empty' ? [] : samplePlugs(sample === 'plugs'), watts: 0, monthWh: 25_360, price: 11.5,
  }
  let mcp = sampleMcp()
  function showMcp(next: Partial<Mcp>) {
    mcp = { ...mcp, ...next }
    handlers.mcp.forEach((handler) => handler(mcp))
  }
  let settings: Settings = { autostart: true, alertWatts: 0, alertMinutes: 0, alertOffline: false }
  const wait = (ms = delay) => new Promise((resolve) => setTimeout(resolve, ms))

  function show(next: Partial<AppState>) {
    state = { ...state, ...next }
    state.watts = state.plugs.reduce((sum, plug) => sum + (plug.watts ?? 0), 0)
    handlers.state.forEach((handler) => handler(state))
  }
  const edit = (ip: string, next: Partial<Plug>) => show({ plugs: state.plugs.map((plug) => plug.ip === ip ? { ...plug, ...next } : plug) })
  function guard() { if (!state.signedIn) throw new ApiError('auth', state.message) }
  show({})

  function switchPlug({ ip, online, color }: Plug, on: boolean) {
    edit(ip, { on, pending: true })
    setTimeout(() => {
      if (online) edit(ip, { pending: false, watts: on ? USUAL[color] : 0 })
      else { edit(ip, { on: false, pending: false }); show({ message: 'A plug did not answer in time. Check that it is on and connected, then try again.' }) }
    }, delay * 4)
  }

  if (delay) setInterval(() => {
    if (state.signedIn) show({ plugs: state.plugs.map((plug) => plug.on && plug.online && !plug.pending ? { ...plug, watts: USUAL[plug.color] * wave(Math.floor(seconds() / 5), plug.color) } : plug) })
  }, 5000)

  return {
    getState: async () => { await wait(); return state },
    signIn: async (email, password) => {
      await wait()
      show({ email, signedIn: true, signingIn: true, message: '' })
      setTimeout(() => {
        if (password === 'wrong') show({ signedIn: false, signingIn: false, message: 'Login failed. Check your Tapo email and password.' })
        else show({ signingIn: false, message: 'Signed in. Your plugs are connected.', plugs: samplePlugs(true) })
      }, delay * 6)
    },
    scan: async () => {
      await wait(); guard()
      show({ scanning: true, message: '' })
      setTimeout(() => show({ scanning: false, message: state.plugs.length ? `Found ${state.plugs.length} plugs` : 'No P110 plug found' }), delay * 8)
    },
    setPower: async (ip, on) => { await wait(); guard(); switchPlug(state.plugs.find((plug) => plug.ip === ip)!, on) },
    setAllPower: async (on) => { await wait(); guard(); state.plugs.forEach((plug) => switchPlug(plug, on)) },
    setTimer: async (ip, minutes, on) => { await wait(); guard(); setTimeout(() => edit(ip, { timer: { at: seconds() + minutes * 60, on } }), delay) },
    clearTimer: async (ip) => { await wait(); guard(); setTimeout(() => edit(ip, { timer: null }), delay) },
    rename: async (ip, name) => { await wait(); edit(ip, { name: name.trim() || NAMES[state.plugs.findIndex((plug) => plug.ip === ip)] }) },
    getPower: async (hours) => { await wait(); return samplePower(sample === 'plugs' ? state.plugs : [], hours) },
    loadEnergy: async () => { await wait(); handlers.energy.forEach((handler) => handler(null)) },
    getEnergy: async (range, ips) => {
      await wait()
      const plugs = state.plugs.filter((plug) => !ips || ips.includes(plug.ip)), { kind, keys, known } = keysOf(range)
      const scale = { hour: 40, day: 900, month: 26_000 }[kind]
      const total = (wh: number, minutes: number) => ({ wh, minutes, cost: state.price ? wh / 1000 * state.price : null })
      const has = sample === 'plugs' && plugs.length > 0
      return {
        today: has ? total(plugs.reduce((sum, plug) => sum + (plug.todayWh ?? 0), 0), 1210) : { wh: null, minutes: null, cost: null },
        month: has ? total(6340 * plugs.length, 21_400) : { wh: null, minutes: null, cost: null },
        reporting: has ? plugs.length : 0, plugs: plugs.length,
        usage: has ? 'Last 7 days: 14.20 kWh, on 96 h 10 m. Last 30 days: 61.05 kWh, on 402 h 35 m.' : '',
        stored: has ? '640 days stored since 28 Mar 2025' : 'No daily history stored',
        kind, keys: has ? keys : [], known: has ? known : 0,
        lines: plugs.map((plug) => ({ id: plug.ip, name: plug.name, color: plug.color, wh: has ? keys.map((_, n) => plug.color === 1 && n < 3 ? null : Math.round(scale * wave(n * 5, plug.color) * (1 + plug.color) / 3)) : [] })),
        note: has && known < keys.length ? 'Lighter dashed columns are a forecast.' : '', error: '', loading: false,
      }
    },
    setPrice: async (price) => { await wait(); show({ price }); handlers.energy.forEach((handler) => handler(null)) },
    copyCsv: async () => { await wait(); return { saved: true } },
    exportCsv: async () => { await wait(); return { saved: true } },
    getSettings: async () => { await wait(); return settings },
    saveSettings: async (next) => { await wait(); settings = next },
    getVersion: async () => { await wait(); return '0.1.1' },
    checkUpdate: async () => { await wait(); return { latest: '0.2.0', newer: true } },
    openRelease: async () => { await wait() },
    getMcp: async () => { await wait(); return mcp },
    setMcp: async (on) => { await wait(); showMcp({ enabled: on, running: on }) },
    setMcpCategory: async (id, on) => { await wait(); showMcp({ categories: mcp.categories.map((one) => one.id === id ? { ...one, on } : one) }) },
    setMcpTool: async (name, on) => { await wait(); showMcp({ categories: mcp.categories.map((one) => ({ ...one, tools: one.tools.map((tool) => tool.name === name ? { ...tool, on } : tool) })) }) },
    copyMcp: async () => { await wait() },
    newMcpKey: async () => { await wait() },
    on: (event, handler) => {
      const group = handlers[event] as Set<(data: Events[typeof event]) => void>
      group.add(handler)
      return () => { group.delete(handler) }
    },
  }
}
