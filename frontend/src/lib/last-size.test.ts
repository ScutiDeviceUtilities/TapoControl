import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import { nextTick, ref } from 'vue'
import { lastSize, saveSize, useLastCount } from './last-size'

test('a list expects as many rows as last time, and at least one', async () => {
  const count = ref<number>()
  let expected!: ReturnType<typeof useLastCount>
  const open = () => mount({ setup() { expected = useLastCount('test', () => count.value); return () => null } })
  open()
  expect(expected.value).toBe(3)
  count.value = 7
  await nextTick()
  count.value = undefined
  open()
  expect(expected.value).toBe(7)
  count.value = 0
  await nextTick()
  expect(expected.value).toBe(1)
})

test('a broken saved size counts as none', () => {
  saveSize('broken', NaN)
  expect(lastSize('broken', 4)).toBe(4)
})
