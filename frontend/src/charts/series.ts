/** A `null` is a gap: nothing was measured. */
export interface Series { name: string; color: string; values: (number | null)[] }
export interface Slice { name: string; color: string; value: number }
export interface Bar { name: string; icon: string; note?: string; value: number; text: string; color?: string }
export interface Check { state: 'ok' | 'slow' | 'failed' | 'unknown'; text: string }
export interface ChartTable { head: string[]; rows: (string | number)[][] }
export interface Tile { label: string; value: string; detail: string; change?: string; share?: number; color?: string }
export interface StatTab { label: string; kind: 'columns' | 'lines'; series: Series[]; format: (value: number) => string; top?: number; empty: boolean; tiles: Tile[] }

/** Fixed order, checked for colour blindness. A series keeps its colour when others go. A seventh one goes into "Other". */
export const COLORS = [1, 2, 3, 4, 5, 6].map((n) => `var(--chart-${n})`)

export const sum = (values: (number | null)[]) => values.reduce<number>((total, value) => total + (value ?? 0), 0)

export function axis(top: number): number[] {
  const rough = Math.max(top, 1e-9) / 4
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = ([1, 2, 5].find((size) => size * power >= rough) ?? 10) * power
  return Array.from({ length: Math.ceil(top / step - 1e-9) + 1 }, (_, index) => +(index * step).toPrecision(12))
}

export function thinned(ticks: string[], every: number): { at: number; text: string }[] {
  const kept: { at: number; text: string }[] = []
  ticks.forEach((text, at) => {
    const last = kept.at(-1)
    if (text !== ticks[at - 1] && (!last || at - last.at >= every)) kept.push({ at, text })
  })
  return kept
}

export function tableOf(first: string, labels: string[], series: Series[], format: (value: number) => string): ChartTable {
  return {
    head: [first, ...series.map((item) => item.name)],
    rows: labels.map((label, index) => [label, ...series.map(({ values }) => {
      const value = values[index] ?? null
      return value === null ? 'No data' : format(value)
    })]),
  }
}
