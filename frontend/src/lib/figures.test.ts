import { expect, test } from 'vitest'
import { byDay } from './by-day'
import { bytes, change, duration, number, part, points, share } from './figures'

test('figures read short and never jump a unit', () => {
  expect([9412, 12_345, null].map(number)).toEqual(['9,412', '12.3K', 'No data'])
  expect([0, 999.4, 999.9, 1240, 59_990, 90_000, 3_599_999, 5_400_000].map(duration)).toEqual(['0 ms', '999 ms', '1 s', '1.2 s', '1 min', '1.5 min', '1 h', '1.5 h'])
  expect([0, 999, 4_200_000, 48_000_000].map(bytes)).toEqual(['0 B', '999 B', '4.2 MB', '48 MB'])
  expect([part(1, 1000), part(0, 1000), part(0, 0), share(.425)]).toEqual(['< 1%', '0%', 'No data', '43%'])
})

test('a change shows its direction, and nothing when the time before is empty', () => {
  expect([change(110, 100), change(50, 100), change(100, 100), change(5000, 1), change(5, 0)]).toEqual(['10% ↑', '50% ↓', 'Same', '> 999% ↑', undefined])
  expect([points(.42, .4), points(.1, null)]).toEqual(['2 pts ↑', undefined])
})

test('rows group by local day', () => {
  const now = new Date(2026, 2, 1, 0, 30)
  const at = (...date: [number, number, number, number]) => new Date(...date).getTime() / 1000
  const days = byDay([at(2026, 2, 1, 0), at(2026, 1, 28, 23), at(2026, 1, 28, 1), at(2026, 1, 27, 9)], (time) => time, now)
  expect(days.map(({ title, rows }) => [title, rows.length]).slice(0, 2)).toEqual([['Today', 1], ['Yesterday', 2]])
  expect(days).toHaveLength(3)
})
