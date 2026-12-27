import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { HOLD_MS, press } from './usePress'

beforeEach(() => { vi.useFakeTimers(); document.body.innerHTML = '<button>Save</button>' })
afterEach(() => { vi.useRealTimers() })
const button = () => document.querySelector('button')!

test('slow work shows loading by itself, ignores a second press, then shows the result and restores', async () => {
  const work = vi.fn(() => new Promise((done) => setTimeout(done, 500)))
  const first = press(button(), work, { loading: 'Saving', done: 'Saved' })
  expect(button().getAttribute('aria-disabled')).toBe('true')
  await vi.advanceTimersByTimeAsync(150)
  expect(button().textContent).toBe('Saving')
  expect(await press(button(), work)).toBeNull()
  await vi.advanceTimersByTimeAsync(400)
  await first
  expect(button().textContent).toBe('Saved')
  await vi.advanceTimersByTimeAsync(100)
  expect(document.querySelector('[role=status]')!.textContent).toBe('Saved')
  await vi.advanceTimersByTimeAsync(HOLD_MS)
  expect(button().textContent).toBe('Save')
  expect(button().hasAttribute('aria-disabled')).toBe(false)
  expect(work).toHaveBeenCalledTimes(1)
})

test('instant work never shows loading, and a failure says so', async () => {
  await press(button(), () => { throw new Error('No') }, { loading: 'Saving' })
  expect(button().textContent).toBe('Failed')
  await vi.advanceTimersByTimeAsync(200)
  expect(button().textContent).toBe('Failed')
})

test('a label the page changed meanwhile stays', async () => {
  await press(button(), () => {})
  button().textContent = 'Restore'
  await vi.advanceTimersByTimeAsync(HOLD_MS)
  expect(button().textContent).toBe('Restore')
})

test('a button that its own work took away shows no result', async () => {
  await press(button(), () => button().remove(), { done: 'Saved' })
  await vi.advanceTimersByTimeAsync(100)
  expect(document.querySelector('[role=status]')?.textContent ?? '').not.toBe('Saved')
})
