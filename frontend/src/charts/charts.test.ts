import { mount } from '@vue/test-utils'
import { expect, test, vi } from 'vitest'
import { axis, thinned } from './series'
import { traceOf } from './trace'
import TimeChart from './TimeChart.vue'

vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })

test('the axis is clean and reaches the top', () => {
  expect(axis(7)).toEqual([0, 2, 4, 6, 8])
  expect(axis(.3)).toEqual([0, .1, .2, .3])
  expect(axis(100)).toEqual([0, 50, 100])
  expect(thinned(['a', 'a', 'b', 'c', 'd'], 2).map(({ text }) => text)).toEqual(['a', 'b', 'd'])
})

test('the arrow keys read the values, also of a gap', async () => {
  const chart = mount(TimeChart, { props: { label: 'Load', kind: 'lines', series: [{ name: 'A', color: 'red', values: [1, null, 3] }], ticks: ['1', '2', '3'], labels: ['One', 'Two', 'Three'], format: String } })
  await chart.trigger('focus')
  expect(chart.get('[role=status]').text()).toContain('Three')
  await chart.trigger('keydown', { key: 'ArrowLeft' })
  expect(chart.get('[role=status]').text()).toMatch(/Two.*No data/)
  expect(chart.html()).not.toContain('NaN')
})

test('a small graph keeps gaps, a zero base and odd inputs drawable', () => {
  expect(traceOf([0, 5, 10])).toEqual({ line: 'M0 100L50 50L100 0', area: 'M0 100L50 50L100 0L100 100L0 100Z', last: { x: 100, y: 0 } })
  expect(traceOf([5, 10], true).line).toBe('M0 50L100 0')
  expect(traceOf([1, null, 3, null])).toMatchObject({ line: 'M0 100L0 100M66.67 0L66.67 0', last: undefined })
  expect([traceOf([4]), traceOf([0, 0], true), traceOf([null])].map(({ line }) => line)).toEqual(['M100 50L100 50', 'M0 100L100 100', ''])
})
