export interface Trace { line: string; area: string; last?: { x: number; y: number } }

/** A `null` leaves a gap. `fromZero` keeps the size of a filled shape honest; without it the line uses the whole height. */
export function traceOf(values: (number | null)[], fromZero = false): Trace {
  const known = values.filter((value) => value !== null)
  if (!known.length) return { line: '', area: '' }
  const low = Math.min(...known, ...fromZero ? [0] : [])
  const high = Math.max(...known, ...fromZero ? [0] : [])
  const round = (value: number) => +value.toFixed(2)
  const x = (index: number) => values.length > 1 ? round(index / (values.length - 1) * 100) : 100
  const y = (value: number) => high === low ? fromZero ? 100 : 50 : round((high - value) / (high - low) * 100)

  const runs: { x: number; y: number }[][] = []
  values.forEach((value, index) => {
    if (value === null) return
    if (!index || values[index - 1] === null) runs.push([])
    runs.at(-1)!.push({ x: x(index), y: y(value) })
  })
  const path = (run: { x: number; y: number }[]) => run.map((point) => `L${point.x} ${point.y}`).join('').replace('L', 'M')
  const base = y(fromZero ? 0 : low)
  return {
    // A single value still draws a dot: the line has round ends.
    line: runs.map((run) => path(run.length > 1 ? run : [run[0], run[0]])).join(''),
    area: runs.map((run) => `${path(run)}L${run.at(-1)!.x} ${base}L${run[0].x} ${base}Z`).join(''),
    last: values.at(-1) === null ? undefined : runs.at(-1)!.at(-1),
  }
}
