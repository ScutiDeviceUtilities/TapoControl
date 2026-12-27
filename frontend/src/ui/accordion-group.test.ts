import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import { h } from 'vue'
import AccordionGroup from './AccordionGroup.vue'

const rows = [{ id: 'a', title: 'First', open: true }, { id: 'b', title: 'Second' }]

// The browser closes the others by their shared name; jsdom does not.
test('single gives the rows of one group a name that no other group has', async () => {
  const page = mount(() => [true, true, false].map((single) => h(AccordionGroup, { label: 'Test', rows, single }, { a: () => 'Text' })))
  const [first, second, free] = page.findAll('[role=group]').map((group) => group.findAll('details').map((row) => row.attributes('name')))
  expect(first[0]).toBeTruthy()
  expect(first[1]).toBe(first[0])
  expect(second[1]).toBe(second[0])
  expect(second[0]).not.toBe(first[0])
  expect(free).toEqual([undefined, undefined])
  expect(page.findAll('details')[0].attributes('open')).toBeDefined()
  expect(page.findAll('details')[1].attributes('open')).toBeUndefined()
})
