import { onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { errorText } from './format'

const seen = new Map<string, unknown>()

/** Data that depends on a choice, named by `name`. The last answer for the same name shows at once.
 * An answer for an earlier choice is never shown. */
export function useView<T>(name: () => string, load: () => Promise<T>) {
  const data = shallowRef<T>()
  const error = ref('')
  let running = false, again = false, gone = false
  let ended: Promise<void> = Promise.resolve()

  async function run() {
    running = true
    do {
      again = false
      const key = name()
      try {
        const value = await load()
        seen.set(key, value)
        if (key === name()) { data.value = value; error.value = '' }
      } catch (caught) {
        if (key === name()) error.value = errorText(caught)
      }
    } while (again && !gone)
    running = false
  }
  /** Answers whether it worked. */
  async function reload(): Promise<boolean> {
    if (running) again = true
    else ended = run()
    await ended
    return !error.value
  }

  watch(name, (key) => {
    data.value = seen.get(key) as T | undefined
    error.value = ''
    void reload()
  }, { immediate: true })
  onBeforeUnmount(() => { gone = true })
  return { data, error, reload }
}
