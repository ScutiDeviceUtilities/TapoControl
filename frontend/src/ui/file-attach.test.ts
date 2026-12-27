import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import FileAttach from './FileAttach.vue'

const file = (name: string, type: string, size = 10) => Object.defineProperty(new File(['x'], name, { type, lastModified: 1 }), 'size', { value: size })
function open(props = {}) {
  const page = mount(FileAttach, { props: { modelValue: [] as File[], 'onUpdate:modelValue': (files: File[]) => page.setProps({ modelValue: files }), ...props } })
  const drop = (...files: File[]) => page.get('.place').trigger('drop', { dataTransfer: { types: ['Files'], files, items: [] } })
  return { page, drop, names: () => page.findAll('.name').map((name) => name.text()) }
}

test('dropped files are checked for type, size, number and repeats', async () => {
  const { page, drop, names } = open({ accept: 'image/*, .pdf', max: 3, maxSize: 1 })
  await drop(file('a.png', 'image/png'), file('B.PDF', ''), file('c.exe', 'application/x-msdownload'), file('d.png', 'image/png', 2 * 1024 ** 2))
  expect(names()).toEqual(['a.png', 'B.PDF'])
  expect(page.get('[role=alert]').text()).toContain('“c.exe” has a type')
  expect(page.get('[role=alert]').text()).toContain('“d.png” is larger than 1 MB')
  await drop(file('a.png', 'image/png'), file('e.png', 'image/png'), file('f.png', 'image/png'))
  expect(names()).toEqual(['a.png', 'B.PDF', 'e.png'])
  expect(page.get('[role=alert]').text()).toBe('Only 3 files fit. Left out: 1.')
  await page.get('[aria-label="Remove a.png"]').trigger('click')
  expect(names()).toEqual(['B.PDF', 'e.png'])
})

test('with max 1 a new file replaces the old one, but a refused file does not', async () => {
  const { drop, names } = open({ accept: '.txt', max: 1 })
  await drop(file('a.txt', 'text/plain'))
  await drop(file('b.txt', 'text/plain'))
  expect(names()).toEqual(['b.txt'])
  await drop(file('c.exe', ''))
  expect(names()).toEqual(['b.txt'])
})

test('without drop the field ignores dropped files', async () => {
  const { drop, names } = open({ drop: false })
  await drop(file('a.txt', 'text/plain'))
  expect(names()).toEqual([])
})
