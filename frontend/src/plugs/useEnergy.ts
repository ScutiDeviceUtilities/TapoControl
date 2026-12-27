import { onBeforeUnmount, onMounted } from 'vue'
import { useApi } from '../api/api'
import type { EnergyRange } from '../api/api'
import { useView } from '../lib/useView'

const LOAD_EVERY_MS = 60_000

/** Asks the plugs for their energy totals while a page shows them. */
export function useEnergyLoad() {
  const api = useApi()
  // Its result, a failure too, comes in the energy view.
  const load = () => { api.loadEnergy().catch(() => {}) }
  let timer: ReturnType<typeof setInterval> | undefined
  onMounted(() => { load(); timer = setInterval(load, LOAD_EVERY_MS) })
  onBeforeUnmount(() => clearInterval(timer))
}

export function useEnergy(range: () => EnergyRange, ip: () => string | undefined = () => undefined) {
  const api = useApi()
  const view = useView(() => `energy.${range()}.${ip() ?? ''}`, () => api.getEnergy(range(), ip() ? [ip()!] : undefined))
  onBeforeUnmount(api.on('energy', () => { void view.reload() }))
  return view
}
