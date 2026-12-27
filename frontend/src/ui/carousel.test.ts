import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { nextTick } from 'vue'
import CarouselStrip from './CarouselStrip.vue'

const WIDTH = 400
beforeEach(() => vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'cancelAnimationFrame', 'performance'] }))
afterEach(() => vi.useRealTimers())

function strip() {
  const page = mount(CarouselStrip, { props: { label: 'Test', count: 3 }, slots: { default: '<template #default="{ index }">Slide text {{ index }}</template>' } })
  const track = page.get('.track')
  // jsdom has no layout, scrolling or pointer capture.
  let left = 0
  Object.defineProperty(track.element, 'clientWidth', { value: WIDTH })
  Object.defineProperty(track.element, 'scrollLeft', {
    get: () => left,
    set: (value: number) => {
      left = Math.min(WIDTH * 2, Math.max(0, value))
      track.element.dispatchEvent(new Event('scroll'))
    },
  })
  track.element.setPointerCapture = () => {}
  const settle = async () => {
    vi.advanceTimersByTime(500)
    await nextTick()
  }
  const press = (name: string) => page.get(`button[aria-label="${name}"]`).trigger('click')
  const active = () => page.findAll('.slide').filter((slide) => slide.attributes('inert') === undefined).map((slide) => slide.text())
  const pointer = (type: string, clientX: number, pointerType = 'mouse') => {
    const event = new MouseEvent(type, { clientX, button: 0, bubbles: true })
    track.element.dispatchEvent(Object.assign(event, { pointerId: 1, pointerType }))
  }
  const drag = async (way: number) => {
    pointer('pointerdown', 200)
    pointer('pointermove', 200 + way)
    pointer('pointerup', 200 + way)
    await settle()
  }
  return { page, track, settle, press, active, pointer, drag }
}

test('buttons and dots move the slides, go around the ends, and leave only the current slide active', async () => {
  const { page, press, settle, active, track } = strip()
  const go = async (name: string) => {
    await press(name)
    await settle()
    return page.get('.dots [aria-current]').attributes('aria-label')
  }
  expect(active()).toEqual(['Slide text 0'])
  expect(await go('Previous slide')).toBe('Slide 3')
  expect(active()).toEqual(['Slide text 2'])
  expect(await go('Next slide')).toBe('Slide 1')
  expect(await go('Slide 2')).toBe('Slide 2')
  expect(active()).toEqual(['Slide text 1'])

  track.element.scrollLeft = WIDTH * 1.8
  await nextTick()
  expect(active()).toEqual(['Slide text 2'])
})

test('a change slides there, and a second press during the slide counts', async () => {
  const { press, settle, active, track } = strip()
  await press('Next slide')
  vi.advanceTimersByTime(100)
  expect(track.element.scrollLeft).toBeGreaterThan(0)
  expect(track.element.scrollLeft).toBeLessThan(WIDTH)
  await press('Next slide')
  await settle()
  expect(active()).toEqual(['Slide text 2'])
})

test('a drag changes one slide, a short one goes back, and the ends hold', async () => {
  const { active, drag } = strip()
  await drag(150)
  expect(active()).toEqual(['Slide text 0'])
  await drag(-150)
  expect(active()).toEqual(['Slide text 1'])
  await drag(-30)
  expect(active()).toEqual(['Slide text 1'])
  await drag(150)
  expect(active()).toEqual(['Slide text 0'])
})

test('the click that ends a drag is dropped, the next one is not', async () => {
  const { page, track, drag } = strip()
  const clicked = vi.fn()
  page.element.addEventListener('click', clicked)
  await drag(-150)
  await track.trigger('click')
  expect(clicked).not.toHaveBeenCalled()
  await track.trigger('click')
  expect(clicked).toHaveBeenCalledOnce()
})
