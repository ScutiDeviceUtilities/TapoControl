import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { nextTick, ref } from 'vue'
import AppDialog from './AppDialog.vue'

// jsdom does not open dialogs. This must exist before dialog-motion.ts wraps it.
vi.hoisted(() => {
  HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', '') }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
    this.dispatchEvent(new Event('close'))
  }
})

beforeEach(() => { vi.useFakeTimers() })
afterEach(() => { vi.useRealTimers(); document.body.innerHTML = '' })

async function openDrawer(busy = false) {
  const open = ref(false)
  const page = mount({
    components: { AppDialog },
    setup: () => ({ open, busy }),
    template: `<AppDialog v-model:open="open" label="Test" data-side="right">
      <button data-close :disabled="busy">Close</button><button autofocus>Done</button>
    </AppDialog>`,
  }, { attachTo: document.body })
  const drawer = page.get('dialog').element as HTMLDialogElement
  drawer.getBoundingClientRect = () => new DOMRect(600, 0, 400, 800)
  open.value = true
  await nextTick()
  const press = (clientX: number) => ['pointerdown', 'click'].forEach((type) => drawer.dispatchEvent(new MouseEvent(type, { clientX, clientY: 100, bubbles: true })))
  const animationEnd = (animationName: string, pseudoElement = '') => drawer.dispatchEvent(Object.assign(new Event('animationend'), { animationName, pseudoElement }))
  const shown = () => drawer.hasAttribute('open')
  return { open, drawer, press, animationEnd, shown }
}

test('a drawer keeps its side, focuses its primary button, and closes after it has slid out', async () => {
  const { open, drawer, animationEnd, shown } = await openDrawer()
  expect(drawer.dataset.side).toBe('right')
  expect(shown()).toBe(true)
  expect(document.activeElement?.textContent).toBe('Done')

  open.value = false
  await nextTick()
  animationEnd('backdrop-off', '::backdrop')
  expect(shown()).toBe(true)
  animationEnd('drawer-off')
  expect(shown()).toBe(false)
})

test('a press outside or Escape closes a drawer, a press inside does not', async () => {
  const first = await openDrawer()
  first.press(700)
  vi.runAllTimers()
  expect(first.open.value).toBe(true)
  first.press(100)
  vi.runAllTimers()
  expect(first.open.value).toBe(false)

  const second = await openDrawer()
  second.drawer.dispatchEvent(new Event('cancel', { cancelable: true }))
  vi.runAllTimers()
  expect(second.open.value).toBe(false)
})

test('a busy drawer stays open', async () => {
  const { open, drawer, press, shown } = await openDrawer(true)
  press(100)
  drawer.dispatchEvent(new Event('cancel', { cancelable: true }))
  vi.runAllTimers()
  expect(shown()).toBe(true)
  expect(open.value).toBe(true)
})
