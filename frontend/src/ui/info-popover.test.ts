import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import { nextTick } from 'vue'
import InfoPopover from './InfoPopover.vue'

// jsdom has no popovers: the browser's own open and close are not covered here.
globalThis.ResizeObserver ??= class { observe() {} unobserve() {} disconnect() {} }

test('the button is tied to its own popover and says whether it is open', async () => {
  const page = mount({
    components: { InfoPopover },
    template: '<div><InfoPopover label="First">One</InfoPopover><InfoPopover label="Second">Two</InfoPopover></div>',
  }, { attachTo: document.body })
  const buttons = page.findAll('button')
  const target = (index: number) => document.getElementById(buttons[index].attributes('popovertarget')!)!
  const expanded = () => buttons.map((button) => button.attributes('aria-expanded'))
  const toggle = async (newState: string) => {
    target(1).dispatchEvent(Object.assign(new Event('toggle'), { newState }))
    await nextTick()
  }

  expect(buttons.map((button) => button.attributes('aria-label'))).toEqual(['First', 'Second'])
  expect([target(0), target(1)].map((node) => [node.textContent, node.hasAttribute('popover')])).toEqual([['One', true], ['Two', true]])
  expect(expanded()).toEqual(['false', 'false'])
  await toggle('open')
  expect(expanded()).toEqual(['false', 'true'])
  await toggle('closed')
  expect(expanded()).toEqual(['false', 'false'])
})
