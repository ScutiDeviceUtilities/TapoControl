import { enableAutoUnmount, mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import DragLists from './DragLists.vue'

enableAutoUnmount(afterEach)
afterEach(() => { vi.restoreAllMocks() })
// jsdom has no layout: two lists side by side, 100px wide, rows of 40px.
beforeEach(() => {
  vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
    const section = this.closest<HTMLElement>('[data-list]')
    const left = section?.dataset.list === 'b' ? 100 : 0
    if (!this.dataset.item) return new DOMRect(left, 0, 100, 400)
    return new DOMRect(left, [...this.parentElement!.children].indexOf(this) * 40, 100, 40)
  })
})
globalThis.DOMRect ??= class { constructor(public x: number, public y: number, public width: number, public height: number) {} get left() { return this.x } get top() { return this.y } get right() { return this.x + this.width } get bottom() { return this.y + this.height } } as unknown as typeof DOMRect

function open(props = {}) {
  const item = (name: string) => ({ id: name, name })
  const page = mount(DragLists<{ id: string; name: string }>, { attachTo: document.body, global: { stubs: { 'transition-group': false } }, props: {
    label: 'Test', modelValue: [{ id: 'a', items: ['1', '2', '3'].map(item) }, { id: 'b', items: [item('4')] }],
    'onUpdate:modelValue': (lists: { id: string; items: { id: string; name: string }[] }[]) => page.setProps({ modelValue: lists }), ...props,
  } })
  const order = () => page.findAll('[data-list]').map((list) => list.findAll('[data-item]').map((row) => row.attributes('data-item')).join(''))
  const row = (id: string) => page.get(`[data-item="${id}"]`)
  const drag = async (id: string, x: number, y: number, pointerType = 'mouse') => {
    await row(id).trigger('pointerdown', { button: 0, pointerId: 1, pointerType, clientX: 10, clientY: 10 })
    await page.trigger('pointermove', { pointerId: 1, buttons: 1, clientX: x, clientY: y })
  }
  const release = () => page.trigger('pointerup', { pointerId: 1 })
  return { page, order, row, drag, release }
}

test('a drag changes the order, or moves the item to the other list', async () => {
  const { page, order, drag, release } = open()
  await drag('1', 50, 90)
  expect(order()).toEqual(['123', '4'])
  await release()
  expect(order()).toEqual(['213', '4'])
  await drag('3', 150, 5)
  await release()
  await vi.waitFor(() => expect(order()).toEqual(['21', '34']))
  expect(page.emitted('move')).toEqual([[{ id: '1', from: 'a', to: 'a', index: 1 }], [{ id: '3', from: 'a', to: 'b', index: 0 }]])
})

test('Escape cancels, a finger needs the handle, and across can be off', async () => {
  const { page, order, drag, release } = open()
  await drag('1', 150, 90)
  dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
  await release()
  await drag('1', 150, 90, 'touch')
  await release()
  expect(order()).toEqual(['123', '4'])
  await page.setProps({ across: false })
  await drag('1', 150, 390)
  await release()
  expect(order()).toEqual(['231', '4'])
})

test('the arrow keys move the item and keep the focus on it', async () => {
  const { page, order, row } = open()
  const press = (id: string, key: string) => row(id).get('.handle').trigger('keydown', { key })
  await press('1', 'ArrowUp')
  expect(order()).toEqual(['123', '4'])
  await press('1', 'ArrowDown')
  expect(order()).toEqual(['213', '4'])
  await press('1', 'ArrowRight')
  await vi.waitFor(() => expect(order()).toEqual(['23', '41']))
  expect(document.activeElement).toBe(row('1').get('.handle').element)
  expect(page.get('[role=status]').text()).toBe('1: place 2.')
})
