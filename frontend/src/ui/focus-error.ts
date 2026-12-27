import { nextTick } from 'vue'

/** Waits until the errors are on the page. */
export async function focusError(form?: HTMLElement) {
  await nextTick()
  form?.querySelector<HTMLElement>('[aria-invalid=true]')?.focus()
}
