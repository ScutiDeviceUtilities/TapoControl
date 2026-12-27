import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { nextTick } from 'vue'
import { closeToast, toast, toasts } from './toast'
import ToastHost from './ToastHost.vue'

beforeEach(() => {
  vi.useFakeTimers()
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  // jsdom has no popovers.
  HTMLElement.prototype.showPopover = () => {}
  const matches = Element.prototype.matches
  vi.spyOn(Element.prototype, 'matches').mockImplementation(function (this: Element, query) { return query !== ':popover-open' && matches.call(this, query) })
})
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); vi.restoreAllMocks() })

test('a toast leaves by itself, waits under the pointer, and an error stays', async () => {
  const page = mount(ToastHost, { props: { expireAfter: 5 } })
  const pass = async (ms: number) => { vi.advanceTimersByTime(ms); await nextTick(); return toasts.map((item) => item.text) }
  toast('Short', 'info', 2)
  toast('Saved', 'positive')
  toast('Failed', 'error')
  await nextTick()
  expect(await pass(1999)).toHaveLength(3)
  expect(await pass(1)).toEqual(['Saved', 'Failed'])

  await page.get('.stack').trigger('pointerenter', { pointerType: 'mouse' })
  toast('Came while held')
  expect(await pass(60_000)).toEqual(['Saved', 'Failed', 'Came while held'])
  await page.get('.stack').trigger('pointerleave')
  expect(await pass(4999)).toHaveLength(3)
  expect(await pass(1)).toEqual(['Failed'])
  expect(await pass(60_000)).toEqual(['Failed'])
  closeToast(toasts[0].id)
  expect(toasts).toHaveLength(0)
})
