import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import SelectMenu from './SelectMenu.vue'

test('a disabled option shows, but a press or the arrow keys never choose it', async () => {
  const options = [{ value: 's', label: 'Small' }, { value: 'm', label: 'Medium', disabled: true }, { value: 'l', label: 'Large' }]
  const page = mount(SelectMenu, { props: { value: 's', options }, attachTo: document.body })
  // jsdom has no popovers.
  const menu = page.get('.menu')
  menu.element.matches = () => false
  const items = menu.findAll('button')
  const press = (item: typeof items[number]) => (item.element as HTMLButtonElement).click()

  expect(items.map((item) => item.text())).toEqual(['Small', 'Medium', 'Large'])
  press(items[1])
  expect(page.emitted('update:value')).toBeUndefined()

  const first = items[0].element as HTMLButtonElement
  first.focus()
  await items[0].trigger('keydown', { key: 'ArrowDown' })
  expect(document.activeElement?.textContent?.trim()).toBe('Large')

  press(items[2])
  expect(page.emitted('update:value')).toEqual([['l']])
  page.unmount()
})
