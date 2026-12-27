import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import { ref } from 'vue'
import TabSet from './TabSet.vue'

test('arrow keys, Home and End choose a tab, focus it and go around the ends', async () => {
  const current = ref('a')
  const page = mount({
    components: { TabSet },
    setup: () => ({ current, tabs: ['a', 'b', 'c'].map((id) => ({ id, label: id })) }),
    template: '<TabSet v-model="current" label="Test" :tabs="tabs"><template #a>First</template><template #c>Third</template></TabSet>',
  }, { attachTo: document.body, global: {} })
  const press = async (key: string) => { await page.get('[role=tablist]').trigger('keydown', { key }); return current.value }
  expect(await press('ArrowLeft')).toBe('c')
  expect(page.get('[role=tabpanel]').text()).toBe('Third')
  expect(document.activeElement?.textContent).toBe('c')
  expect(await press('ArrowRight')).toBe('a')
  expect(await press('End')).toBe('c')
  expect(await press('Home')).toBe('a')
  expect(await press('x')).toBe('a')
})

test('a disabled tab is skipped by the keys, and the list stays reachable when the open tab is disabled', async () => {
  const tabs = [{ id: 'a', label: 'A' }, { id: 'b', label: 'B', disabled: true }, { id: 'c', label: 'C', icon: 'gear' }]
  const page = mount(TabSet, { props: { label: 'Test', tabs, modelValue: 'a', 'onUpdate:modelValue': (modelValue: string) => page.setProps({ modelValue }) }, attachTo: document.body })
  const press = async (key: string) => { await page.get('[role=tablist]').trigger('keydown', { key }); return page.props('modelValue') }
  const stops = () => page.findAll('[role=tab][tabindex="0"]').map((tab) => tab.text())

  expect(await press('ArrowRight')).toBe('c')
  expect(document.activeElement?.textContent).toBe('C')
  expect(await press('ArrowLeft')).toBe('a')
  await page.setProps({ modelValue: 'b' })
  expect(stops()).toEqual(['A'])
  expect(await press('ArrowRight')).toBe('c')
  expect(stops()).toEqual(['C'])
  page.unmount()
})
