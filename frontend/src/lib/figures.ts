const compact = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 })
const plain = new Intl.NumberFormat('en', { maximumFractionDigits: 1 })
const NONE = 'No data'

export const number = (value: number | null) => value === null ? NONE : (Math.abs(value) < 10_000 ? plain : compact).format(value)
export const share = (value: number | null) => value === null ? NONE : `${Math.round(value * 100)}%`
/** A share that never rounds a small part down to nothing. */
export const part = (value: number, whole: number) => value && value / whole < .01 ? '< 1%' : share(whole ? value / whole : null)

export function duration(ms: number | null): string {
  if (ms === null) return NONE
  if (ms < 999.5) return `${Math.round(ms)} ms`
  if (ms < 59_950) return `${+(ms / 1000).toFixed(1)} s`
  return ms < 3_597_000 ? `${+(ms / 60_000).toFixed(1)} min` : `${+(ms / 3_600_000).toFixed(1)} h`
}

export function bytes(size: number | null): string {
  if (size === null) return NONE
  const [step, unit] = ([[1e9, 'GB'], [1e6, 'MB'], [1e3, 'KB']] as const).find(([least]) => size >= least) ?? [1, 'B']
  return `${+(size / step).toFixed(size / step < 10 ? 1 : 0)} ${unit}`
}

const arrow = (text: string, difference: number) => `${text} ${difference < 0 ? '↓' : '↑'}`
export function change(now: number | null, before: number | null | undefined): string | undefined {
  if (now === null || !before) return undefined
  const percent = Math.round((now / before - 1) * 100)
  return percent ? arrow(percent > 999 ? '> 999%' : `${Math.abs(percent)}%`, percent) : 'Same'
}
export function points(now: number | null, before: number | null | undefined): string | undefined {
  if (now === null || before === null || before === undefined) return undefined
  const difference = Math.round((now - before) * 100)
  return difference ? arrow(`${Math.abs(difference)} pts`, difference) : 'Same'
}
