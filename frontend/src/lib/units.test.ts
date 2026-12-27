import { expect, test } from 'vitest'
import { energy } from './units'

test('small amounts stay apart, large ones are in kWh', () => {
  expect([null, 0, 5, 12.5, 99, 100, 25_360].map(energy)).toEqual(['No data', '0 Wh', '5 Wh', '12.5 Wh', '99 Wh', '0.10 kWh', '25.36 kWh'])
})
