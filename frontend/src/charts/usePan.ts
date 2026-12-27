import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import type { Ref } from 'vue'
import { endOf, moved } from './chart-window'
import type { Limits } from './chart-window'

/** The width and height of an element, kept up to date. */
export function useSize(element: Ref<HTMLElement | undefined>) {
  const size = ref({ width: 600, height: 260 })
  let watcher: ResizeObserver | undefined
  onMounted(() => {
    watcher = new ResizeObserver(([{ contentRect: { width, height } }]) => { if (width && height) size.value = { width, height } })
    watcher.observe(element.value!)
  })
  onBeforeUnmount(() => watcher?.disconnect())
  return size
}

/** Moves the view of a chart by drag, wheel and keys. `page` is the size of the view, `pixel` the size of one pixel. */
export function usePan(limits: () => Limits, page: () => number, pixel: () => number) {
  const held = ref<number | null>(null)
  const drag = ref<{ x: number; end: number } | null>(null)
  const end = computed(() => endOf(held.value, limits()))
  const canMove = computed(() => limits().first < limits().last)

  function move(by: number) {
    const next = moved(held.value, by, limits())
    const changed = next !== held.value
    held.value = next
    return changed
  }
  function live() { held.value = null }

  function down(event: PointerEvent) {
    if (event.button || !canMove.value) return
    ;(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId)
    drag.value = { x: event.clientX, end: end.value }
  }
  /** Whether the pointer moves the view now. */
  function track(event: PointerEvent) {
    if (!drag.value) return false
    held.value = moved(drag.value.end, (drag.value.x - event.clientX) * pixel(), limits())
    return true
  }
  function up() { drag.value = null }

  // At the end of the data the wheel scrolls the page again.
  function wheel(event: WheelEvent) {
    if (event.ctrlKey || !canMove.value) return
    const steps = Math.sign(event.deltaX || event.deltaY)
    if (steps && move(steps * page() * .1)) event.preventDefault()
  }
  function key(event: KeyboardEvent) {
    const by = { ArrowLeft: -.25, ArrowRight: .25, PageUp: -.9, PageDown: .9, Home: -Infinity, End: Infinity }[event.key]
    if (by === undefined || !canMove.value) return
    event.preventDefault()
    move(by * page())
  }

  return { held, end, drag, canMove, live, down, track, up, wheel, key }
}
