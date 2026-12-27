import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import ScrollSpy from './ScrollSpy.vue'

const sections = ['Start', 'Use', 'Limits', 'Help'].map((title) => ({ id: title.toLowerCase(), title }))

test('the list marks the section in view, and a press scrolls to a section', async () => {
  const page = mount(ScrollSpy, { props: { label: 'Test', sections } })
  const view = page.get('.view')
  // jsdom has no layout. The last section is too short to reach the top.
  const [clientHeight, scrollHeight] = [340, 500]
  Object.defineProperties(view.element, { clientHeight: { value: clientHeight }, scrollHeight: { value: scrollHeight } })
  view.findAll('section').forEach((part, index) => Object.defineProperty(part.element, 'offsetTop', { value: index * 100 }))
  view.element.scrollTo = ((to: ScrollToOptions) => {
    view.element.scrollTop = Math.min(to.top!, scrollHeight - clientHeight)
    view.element.dispatchEvent(new Event('scroll'))
  }) as typeof view.element.scrollTo

  const marked = () => page.findAll('nav [aria-current]').map((item) => item.text())
  const scroll = async (top: number) => { view.element.scrollTop = top; await view.trigger('scroll'); return marked() }
  const press = async (index: number) => { await page.findAll('nav button')[index].trigger('click'); return marked() }

  expect(marked()).toEqual(['Start'])
  expect(await scroll(60)).toEqual(['Start'])
  expect(await scroll(70)).toEqual(['Use'])
  expect(await press(3)).toEqual(['Help'])
  // The view is at its end here, yet the pressed section stays marked until the reader scrolls.
  expect(await press(2)).toEqual(['Limits'])
  await view.trigger('wheel')
  expect(await scroll(160)).toEqual(['Help'])
  expect(await press(0)).toEqual(['Start'])
})
