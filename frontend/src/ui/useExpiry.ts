import { onBeforeUnmount, watch } from 'vue'
import type { Ref } from 'vue'

interface Expiring { id: number; expireAfter?: number }

/** `after` is in seconds, 0 means never. */
export function useExpiry<T extends Expiring>(shown: Readonly<Ref<T[]>>, paused: Readonly<Ref<boolean>>, after: () => number, expire: (id: number) => void) {
  const timers = new Map<number, ReturnType<typeof setTimeout>>()
  function stop(keep: T[] = []) {
    for (const [id, timer] of timers) {
      if (keep.some((item) => item.id === id)) continue
      clearTimeout(timer)
      timers.delete(id)
    }
  }
  function start() {
    stop(shown.value)
    if (paused.value) return
    for (const { id, expireAfter = after() } of shown.value) {
      if (expireAfter > 0 && !timers.has(id)) timers.set(id, setTimeout(() => expire(id), expireAfter * 1000))
    }
  }
  watch(shown, start, { immediate: true })
  watch([paused, after], () => { stop(); start() })
  onBeforeUnmount(() => stop())
}
