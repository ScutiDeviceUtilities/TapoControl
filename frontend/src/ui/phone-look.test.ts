import { mount } from '@vue/test-utils'
import { afterEach, expect, test, vi } from 'vitest'
import shell from '../styles/shell.css?raw'
import { h, nextTick, ref } from 'vue'
import CarouselPreview from './CarouselPreview.vue'
import MenuPopover from './MenuPopover.vue'
import { narrow } from './narrow'
import { positionMenu } from './useMenuPosition'
import { leaveTip, showTip } from './tip'
import { useStrip } from './useStrip'

afterEach(() => { narrow.value = false; vi.useRealTimers(); vi.restoreAllMocks() })

test('on phones a press beside the sheet closes a menu, a press in it does not', async () => {
  const page = mount(MenuPopover, { attrs: { 'aria-label': 'Actions' }, slots: { default: () => h('span', { class: 'inside' }, 'Text') } })
  const menu = page.get<HTMLElement>('.menu')
  const inside = page.get('.inside')
  const hide = menu.element.hidePopover = vi.fn()
  menu.element.matches = () => true // jsdom has no popovers.
  await menu.trigger('click')
  expect(hide).not.toHaveBeenCalled()
  narrow.value = true
  await inside.trigger('click')
  expect(hide).not.toHaveBeenCalled()
  await menu.trigger('click')
  expect(hide).toHaveBeenCalledOnce()
})

test('only phones show the name of a menu in it', async () => {
  const page = mount(MenuPopover, { attrs: { 'aria-label': 'Actions' } })
  expect(page.find('.menu-title').exists()).toBe(false)
  narrow.value = true
  await nextTick()
  expect(page.get('.menu-title').text()).toBe('Actions')
})

test('a menu that opened on a wide screen drops its place on a phone', () => {
  const menu = document.createElement('div')
  positionMenu(menu, { point: { x: 40, y: 50 } })
  expect(menu.style.left).not.toBe('')
  narrow.value = true
  positionMenu(menu, { point: { x: 40, y: 50 } })
  expect([menu.style.left, menu.style.top, menu.style.width, menu.dataset.placed]).toEqual(['', '', '', ''])
})

test('a tip stays a moment after a finger lifts, and a newer tip is not cut off', () => {
  vi.useFakeTimers()
  HTMLElement.prototype.showPopover = vi.fn()
  const hide = HTMLElement.prototype.hidePopover = vi.fn()
  const leave = (pointerType: string) => leaveTip({ pointerType } as PointerEvent)
  showTip(document.body, 'One')
  hide.mockClear()
  leave('touch')
  expect(hide).not.toHaveBeenCalled()
  showTip(document.body, 'Two')
  hide.mockClear()
  vi.advanceTimersByTime(2000)
  expect(hide).not.toHaveBeenCalled()
  leave('mouse')
  expect(hide).toHaveBeenCalledOnce()
})

test('a strip scrolls its open entry to the middle', async () => {
  const at = ref(0)
  const Strip = { setup() {
    const strip = ref<HTMLElement>()
    useStrip(strip, () => at.value)
    return () => h('div', { ref: strip }, [0, 1].map((n) => h('button', { 'aria-current': n === at.value || undefined })))
  } }
  const page = mount(Strip)
  const scrollTo = page.element.scrollTo = vi.fn()
  Object.defineProperty(page.element, 'clientWidth', { value: 100 })
  const second = page.findAll('button')[1].element
  Object.defineProperties(second, { offsetLeft: { value: 200 }, offsetWidth: { value: 40 } })
  at.value = 1
  await nextTick()
  expect(scrollTo).toHaveBeenCalledWith({ left: 170, behavior: 'smooth' })
})

test('a finger swipes to the next picture; a mouse and a short move do not', async () => {
  const slides = [{ name: 'One', src: 'a' }, { name: 'Two', src: 'b' }, { name: 'Three', src: 'c' }]
  HTMLDialogElement.prototype.showModal ??= () => {}
  const page = mount(CarouselPreview, { props: { slides, open: false, index: 0 } })
  const swipe = async (to: number, pointerType = 'touch') => {
    await page.get('.stage').trigger('pointerdown', { clientX: 200, pointerType })
    await page.get('.stage').trigger('pointerup', { clientX: to, pointerType })
  }
  await swipe(100, 'mouse')
  await swipe(180)
  expect(page.emitted('update:index')).toBeUndefined()
  await swipe(100)
  await swipe(300)
  expect(page.emitted('update:index')).toEqual([[1], [0]])
})

test('a long name cannot make the frame wider than the window', () => {
  expect(shell).toMatch(/^\.shell \{[^}]*grid-template-columns: minmax\(0, 1fr\)/m)
})
