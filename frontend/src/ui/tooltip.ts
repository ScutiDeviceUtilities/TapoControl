import type { ObjectDirective } from 'vue'
import { hideTip, showTip } from './tip'

const texts = new WeakMap<HTMLElement, string>()

/** Adds to the control's name and never replaces it. */
export const vTip: ObjectDirective<HTMLElement, string> = {
  mounted(element, { value }) {
    texts.set(element, value)
    const show = () => showTip(element, texts.get(element)!)
    element.addEventListener('pointerenter', (event) => { if (event.pointerType !== 'touch') show() })
    element.addEventListener('focus', () => { if (element.matches(':focus-visible')) show() })
    element.addEventListener('pointerleave', hideTip)
    element.addEventListener('blur', hideTip)
    element.addEventListener('keydown', ({ key }) => { if (key === 'Escape') hideTip() })
  },
  updated: (element, { value }) => { texts.set(element, value) },
  beforeUnmount: hideTip,
}
