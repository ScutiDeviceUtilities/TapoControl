export interface RowAction {
  id: string
  label: string
  icon: string
  /** `button` is what the user pressed, for `press()`. */
  run: (button: HTMLElement) => unknown
  disabled?: boolean
  /** Tooltip, when it says more than the label. */
  hint?: string
  danger?: boolean
  /** Also a labelled button in the details dialog. */
  primary?: boolean
}

/** At most three icons, or two on phones; the rest goes behind the three dots. */
export function splitActions<A>(actions: A[], phone: boolean): { shown: A[]; more: A[] } {
  const most = phone ? 2 : 3
  const shown = actions.length <= most ? actions.length : phone ? 1 : 3
  return { shown: actions.slice(0, shown), more: actions.slice(shown) }
}
