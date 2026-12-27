import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import StackList from './StackList.vue'

beforeEach(() => {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockReturnValue(40)
})
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks() })

test('messages lie over each other, spread out under the pointer, and close again', async () => {
  const items = [1, 2, 3, 4].map((id) => ({ id }))
  const page = mount(StackList, { props: { items, label: 'Test', side: 'bottom' }, slots: { default: '<template #default="{ item }">Message {{ item.id }}</template>' } })
  await page.vm.$nextTick()
  const reachable = () => page.findAll('.item').filter((item) => item.attributes('inert') === undefined).map((item) => item.text())

  expect(page.attributes('style')).toContain('height: 56px')
  expect(reachable()).toEqual(['Message 4'])
  expect(page.findAll('.item.hidden').map((item) => item.text())).toEqual(['Message 1'])

  await page.trigger('pointerenter', { pointerType: 'mouse' })
  expect(reachable()).toHaveLength(4)
  expect(page.get('.items').attributes('style')).toContain('height: 184px')
  expect(page.attributes('style')).toContain('height: 56px')

  await page.trigger('pointerleave')
  expect(reachable()).toEqual(['Message 4'])

  await page.setProps({ items: items.slice(0, 3) })
  expect(reachable()).toContain('Message 3')
})

test('only the newest are shown, 3 to 10, and an older one comes back when a newer one closes', async () => {
  const items = Array.from({ length: 12 }, (_, index) => ({ id: index + 1 }))
  const page = mount(StackList, { props: { items, label: 'Test' }, slots: { default: '<template #default="{ item }">{{ item.id }}</template>' } })
  const shown = () => page.findAll('.item').map((item) => Number(item.text()))

  expect(shown()).toEqual([8, 9, 10, 11, 12])
  await page.setProps({ items: items.slice(0, 11) })
  expect(shown()).toEqual([7, 8, 9, 10, 11])
  await page.setProps({ max: 1 })
  expect(shown()).toEqual([9, 10, 11])
  await page.setProps({ max: 50 })
  expect(shown()).toHaveLength(10)
})

test('a message expires only after its time in view, so a waiting one gets the full time', async () => {
  vi.useFakeTimers()
  let items = Array.from({ length: 4 }, (_, index) => ({ id: index + 1, expireAfter: index === 3 ? 0 : undefined }))
  const onExpire = (id: number) => { items = items.filter((item) => item.id !== id); page.setProps({ items }) }
  const page = mount(StackList, { props: { items, label: 'Test', max: 3, expireAfter: 10, onExpire } })
  const pass = async (ms: number) => { vi.advanceTimersByTime(ms); await page.vm.$nextTick(); return items.map(({ id }) => id) }

  expect(await pass(9999)).toEqual([1, 2, 3, 4])
  expect(await pass(1)).toEqual([1, 4])
  expect(await pass(9999)).toEqual([1, 4])
  expect(await pass(1)).toEqual([4])
  expect(await pass(60_000)).toEqual([4])
  vi.useRealTimers()
})
