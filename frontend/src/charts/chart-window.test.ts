import { expect, test } from 'vitest'
import { bridgesOf, columnLimits, endOf, moved, runsOf, timeLimits, timeTicks } from './chart-window'

const limits = { first: 100, last: 500 }

test('a view stops at both ends, and follows the newest data again at the end', () => {
  expect(moved(null, 50, limits)).toBeNull()
  expect(moved(null, -50, limits)).toBe(450)
  expect(moved(120, -50, limits)).toBe(100)
  expect(moved(450, 50, limits)).toBeNull()
  expect([moved(null, -Infinity, limits), moved(200, Infinity, limits)]).toEqual([100, null])
})

test('a held view stays while data grows, a live one moves', () => {
  expect([endOf(300, limits), endOf(300, { first: 100, last: 900 })]).toEqual([300, 300])
  expect([endOf(null, limits), endOf(null, { first: 100, last: 900 })]).toEqual([500, 900])
  expect(endOf(50, limits)).toBe(100)
})

test('less data than one view leaves nothing to move', () => {
  expect(timeLimits(undefined, 500, 60)).toEqual({ first: 500, last: 500 })
  expect(timeLimits(480, 500, 60)).toEqual({ first: 500, last: 500 })
  expect(timeLimits(100, 500, 60)).toEqual({ first: 160, last: 500 })
  expect(columnLimits(5, 30)).toEqual({ first: 5, last: 5 })
})

test('a long pause splits the line, and estimates bridge it', () => {
  const runs = runsOf([[0, 1], [5, 1], [60, 2], [65, 2]], 12)
  expect(runs.map((run) => run.length)).toEqual([2, 2])
  expect(bridgesOf(runs, [[50, 9], [30, 8], [99, 7]])).toEqual([[[5, 1], [30, 8], [50, 9], [60, 2]]])
  expect(runsOf([], 12)).toEqual([])
})

test('time names stay inside the view and are not too many', () => {
  for (const span of [600, 3600, 86_400]) {
    const ticks = timeTicks(1_800_000_123, 1_800_000_123 + span, 6)
    expect(ticks.length).toBeGreaterThan(1)
    expect(ticks.length).toBeLessThanOrEqual(7)
    expect(ticks.every((at) => at >= 1_800_000_123 && at <= 1_800_000_123 + span)).toBe(true)
  }
})
