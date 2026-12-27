import { onBeforeUnmount, watch } from 'vue'
import { useApi } from '../api/api'
import type { Hours } from '../api/api'
import { dataOf } from '../lib/data'
import { useView } from '../lib/useView'

const EVERY_MS = 2000

/** The power lines, loaded again when the plugs send something new. */
export function usePower(hours: () => Hours) {
  const api = useApi()
  const view = useView(() => `power.${hours()}`, () => api.getPower(hours()))
  let timer: ReturnType<typeof setTimeout> | undefined
  watch(dataOf(api, 'state'), () => {
    timer ??= setTimeout(() => { timer = undefined; void view.reload() }, EVERY_MS)
  })
  onBeforeUnmount(() => clearTimeout(timer))
  return view
}
