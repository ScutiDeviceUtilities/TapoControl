import { mount } from '@vue/test-utils'
import { beforeAll, expect, test } from 'vitest'
import UsageChart from './UsageChart.vue'

beforeAll(() => { globalThis.ResizeObserver ??= class { observe() {} unobserve() {} disconnect() {} } })

const labels = Array.from({ length: 10 }, (_, n) => `Day ${n + 1}`)
const chart = (size = 10) => mount(UsageChart, { props: {
  label: 'Usage', labels, ticks: labels, known: 8, size, format: (value: number) => `${value} Wh`,
  series: [{ name: 'Desk', color: 'red', values: [null, 5, 0, 5, 5, 5, 5, 5, 7, 7] }],
} })

test('forecast columns are marked, and a gap draws nothing', () => {
  const page = chart()
  expect(page.findAll('.column')).toHaveLength(8)
  expect(page.findAll('.column.forecast')).toHaveLength(2)
  expect(page.attributes('aria-label')).toContain('Day 8: 5 Wh')
})

test('the arrow keys move the view and End returns to the newest', async () => {
  const page = chart(4)
  expect(page.findAll('.forecast')).toHaveLength(2)
  await page.trigger('keydown', { key: 'Home' })
  expect(page.findAll('.forecast')).toHaveLength(0)
  expect(page.find('.chart-live').exists()).toBe(true)
  await page.trigger('keydown', { key: 'End' })
  expect(page.findAll('.forecast')).toHaveLength(2)
  expect(page.find('.chart-live').exists()).toBe(false)
})
