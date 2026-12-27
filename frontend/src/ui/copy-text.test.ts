import { expect, test, vi } from 'vitest'
import { copyText } from './copy-text'

test('a refused clipboard falls back to the selection', async () => {
  document.body.innerHTML = '<button></button>'
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: () => Promise.reject(new Error('refused')) } })
  let copied = ''
  document.execCommand = vi.fn(() => { copied = document.querySelector('textarea')!.value; return true })
  await copyText('text', document.querySelector('button')!)
  expect(copied).toBe('text')
  expect(document.querySelector('textarea')).toBeNull()
})
