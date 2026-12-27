import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import StepNav from './StepNav.vue'

test('a disabled step keeps its name but has no address to follow', () => {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/:all(.*)*', component: { template: '<i />' } }] })
  const steps = [{ id: 'a', label: 'A', icon: 'list', to: '/a' }, { id: 'b', label: 'B', icon: 'gear', to: '/b', disabled: true }]
  const page = mount(StepNav, { props: { label: 'Test', current: 'a', steps }, global: { plugins: [router] } })
  const [open, blocked] = page.findAll('a')

  expect(open.attributes()).toMatchObject({ href: '/a', 'aria-current': 'page' })
  expect(blocked.text()).toBe('B')
  expect(blocked.attributes('aria-disabled')).toBe('true')
  expect(blocked.attributes('href')).toBeUndefined()
})
