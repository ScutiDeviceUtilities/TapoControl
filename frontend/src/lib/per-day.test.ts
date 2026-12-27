import { expect, test } from 'vitest'
import { perDay } from './per-day'

test('counts by local day, across a month end, and leaves out older times', () => {
  const at = (month: number, day: number, hour: number) => new Date(2026, month, day, hour).getTime() / 1000
  const days = perDay([at(2, 1, 0), at(2, 1, 9), at(1, 28, 23), at(1, 26, 23)], 3, new Date(2026, 2, 1, 10))
  expect(days.map(({ date, value }) => [date.getDate(), value])).toEqual([[27, 0], [28, 1], [1, 2]])
})
