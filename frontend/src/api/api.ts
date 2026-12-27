import { inject } from 'vue'
import type { InjectionKey } from 'vue'
import type { Host } from './host'

/** Times are Unix seconds, power is in watts, energy in Wh. */
export interface Plug {
  ip: string
  name: string
  model: string
  online: boolean
  on: boolean
  watts: number | null
  /** The plug has not confirmed the last press yet. */
  pending: boolean
  todayWh: number | null
  timer: { at: number; on: boolean } | null
  /** Place in the colour order. */
  color: number
}
export interface AppState {
  email: string
  signedIn: boolean
  /** The login is saved, and no plug has accepted it yet. */
  signingIn: boolean
  message: string
  scanning: boolean
  plugs: Plug[]
  watts: number
  monthWh: number | null
  price: number
}

export type Hours = 0 | 1 | 24
/** `color` is null for the sum of all plugs. */
export interface PowerLine {
  id: string
  name: string
  color: number | null
  points: [number, number][]
  estimates: [number, number][]
  forecast: [number, number][]
}
export interface PowerView { lines: PowerLine[]; span: number; interval: number; note: string }

export type EnergyRange = 'hours' | 'quarter' | 'year' | 'all'
export interface Total { wh: number | null; minutes: number | null; cost: number | null }
export interface EnergyView {
  today: Total
  month: Total
  reporting: number
  plugs: number
  usage: string
  stored: string
  kind: 'hour' | 'day' | 'month'
  /** "13:00", "2026-12-27" or "2026-12". Keys from index `known` are a forecast. */
  keys: string[]
  known: number
  lines: { id: string; name: string; color: number; wh: (number | null)[] }[]
  note: string
  error: string
  loading: boolean
}

export interface Settings { autostart: boolean; alertWatts: number; alertMinutes: number; alertOffline: boolean }
export interface Saved { saved: boolean }

export interface Update { latest: string; newer: boolean }

export interface McpTool { name: string; title: string; on: boolean }
export interface McpCategory { id: string; title: string; hint: string; on: boolean; tools: McpTool[] }
export interface Mcp { enabled: boolean; running: boolean; error: string; url: string; categories: McpCategory[] }
export type McpClient = 'claude' | 'codex' | 'json'

export interface Events { state: AppState; energy: null; mcp: Mcp }

export interface Api {
  getState(): Promise<AppState>
  /** The result comes in the state. */
  signIn(email: string, password: string): Promise<void>
  scan(): Promise<void>
  setPower(ip: string, on: boolean): Promise<void>
  setAllPower(on: boolean): Promise<void>
  setTimer(ip: string, minutes: number, on: boolean): Promise<void>
  clearTimer(ip: string): Promise<void>
  /** An empty name brings back the one from the Tapo app. */
  rename(ip: string, name: string): Promise<void>
  getPower(hours: Hours): Promise<PowerView>
  loadEnergy(): Promise<void>
  getEnergy(range: EnergyRange, ips?: string[]): Promise<EnergyView>
  setPrice(price: number): Promise<void>
  copyCsv(range: EnergyRange, ips?: string[]): Promise<Saved>
  exportCsv(range: EnergyRange, ips?: string[]): Promise<Saved>
  getSettings(): Promise<Settings>
  saveSettings(settings: Settings): Promise<void>
  getVersion(): Promise<string>
  /** Asks GitHub for the newest release. */
  checkUpdate(): Promise<Update>
  /** Opens the download page in the user's browser. */
  openRelease(): Promise<void>
  getMcp(): Promise<Mcp>
  setMcp(on: boolean): Promise<void>
  setMcpCategory(category: string, on: boolean): Promise<void>
  setMcpTool(tool: string, on: boolean): Promise<void>
  /** Puts the text with the key on the clipboard; the page never sees the key. */
  copyMcp(client: McpClient): Promise<void>
  newMcpKey(): Promise<void>
  on<N extends keyof Events>(event: N, handler: (data: Events[N]) => void): () => void
}

export function hostApi({ call, on }: Host): Api {
  return {
    getState: () => call('state'),
    signIn: (email, password) => call('sign_in', { email, password }),
    scan: () => call('scan'),
    setPower: (ip, power) => call('set_power', { ip, on: power }),
    setAllPower: (power) => call('set_all_power', { on: power }),
    setTimer: (ip, minutes, power) => call('set_timer', { ip, minutes, on: power }),
    clearTimer: (ip) => call('clear_timer', { ip }),
    rename: (ip, name) => call('rename', { ip, name }),
    getPower: (hours) => call('power', { hours }),
    loadEnergy: () => call('load_energy'),
    getEnergy: (range, ips) => call('energy', { range, ips }),
    setPrice: (price) => call('set_price', { price }),
    copyCsv: (range, ips) => call('copy_csv', { range, ips }),
    exportCsv: (range, ips) => call('export_csv', { range, ips }),
    getSettings: () => call('settings'),
    saveSettings: ({ autostart, alertWatts, alertMinutes, alertOffline }) => call('save_settings', { autostart, alertWatts, alertMinutes, alertOffline }),
    getVersion: () => call('version'),
    checkUpdate: () => call('check_update'),
    openRelease: () => call('open_release'),
    getMcp: () => call('mcp'),
    setMcp: (enabled) => call('set_mcp', { on: enabled }),
    setMcpCategory: (category, enabled) => call('set_mcp_category', { category, on: enabled }),
    setMcpTool: (tool, enabled) => call('set_mcp_tool', { tool, on: enabled }),
    copyMcp: (client) => call('copy_mcp', { client }),
    newMcpKey: () => call('new_mcp_key'),
    on,
  }
}

export const apiKey: InjectionKey<Api> = Symbol('api')
export const useApi = () => inject(apiKey)!
