import { mount } from '@vue/test-utils'
import { expect, test, vi } from 'vitest'
import { nextTick } from 'vue'
import CarouselStrip from './CarouselStrip.vue'

// jsdom does not open dialogs. This must exist before dialog-motion.ts wraps it.
vi.hoisted(() => {
  HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', '') }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
    this.dispatchEvent(new Event('close'))
  }
})

test('a press opens the preview of that slide, and the strip follows it to the next ones', async () => {
  const slides = ['One', 'Two', 'Three'].map((name) => ({ name, src: `${name}.png`, description: name === 'Two' ? undefined : `About ${name}` }))
  const page = mount(CarouselStrip, { props: { label: 'Test', slides }, attachTo: document.body })
  const dialog = page.get('dialog')
  const shown = () => [dialog.get('h2').text(), dialog.get('img').attributes('src')]
  const current = () => page.get('.dots [aria-current]').attributes('aria-label')

  await page.get('button[aria-label="Preview One"]').trigger('click')
  await nextTick()
  expect(dialog.attributes('open')).toBeDefined()
  expect(shown()).toEqual(['One', 'One.png'])

  await dialog.trigger('keydown', { key: 'ArrowLeft' })
  expect(shown()).toEqual(['Three', 'Three.png'])
  expect(dialog.get('.about .current').text()).toBe('About Three')
  expect(current()).toBe('Slide 3')
  await dialog.findAll('.pager button')[1].trigger('click')
  expect(shown()).toEqual(['One', 'One.png'])
  await dialog.get('[aria-label="Previous picture"]').trigger('click')
  expect(shown()).toEqual(['Three', 'Three.png'])
  await dialog.get('[aria-label="Next picture"]').trigger('click')
  await dialog.trigger('keydown', { key: 'ArrowRight' })
  expect(dialog.get('.about .current').text()).toBe('')

  await dialog.get('[data-close]').trigger('click')
  await vi.waitFor(() => expect(document.activeElement?.getAttribute('aria-label')).toBe('Preview Two'))
  expect(dialog.attributes('open')).toBeUndefined()
  page.unmount()
})
