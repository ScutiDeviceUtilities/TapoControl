/** Where the end of a view may stand: `last` shows the newest data, `first` the oldest. */
export interface Limits { first: number; last: number }
export type Point = [at: number, value: number]

/** The end of the view. `null` follows the newest data. */
export const endOf = (held: number | null, { first, last }: Limits) => held === null ? last : Math.min(last, Math.max(first, held))

/** The view after a move. At the newest data it follows again. */
export function moved(held: number | null, by: number, limits: Limits): number | null {
  const next = Math.max(limits.first, endOf(held, limits) + by)
  return next >= limits.last ? null : next
}

/** Limits in seconds: the start of the view stays on data. */
export function timeLimits(oldest: number | undefined, last: number, span: number): Limits {
  return { first: oldest === undefined ? last : Math.min(last, oldest + span), last }
}

/** Limits in columns. */
export const columnLimits = (count: number, size: number): Limits => ({ first: Math.min(size, count), last: count })

/** Readings without a break; a longer pause than `gap` starts a new run. */
export function runsOf(points: Point[], gap: number): Point[][] {
  const runs: Point[][] = []
  points.forEach((point, index) => {
    if (index && point[0] - points[index - 1][0] <= gap) runs.at(-1)!.push(point)
    else runs.push([point])
  })
  return runs
}

/** From run to run, through the estimates between them. */
export const bridgesOf = (runs: Point[][], estimates: Point[]): Point[][] => runs.slice(1).map((run, index) => {
  const before = runs[index].at(-1)!, after = run[0]
  return [before, ...estimates.filter(([at]) => at > before[0] && at < after[0]).sort((a, b) => a[0] - b[0]), after]
})

/** Room for the longest name on the value axis, at 11px. */
export const axisRoom = (names: string[]) => 14 + 6.5 * Math.max(0, ...names.map(({ length }) => length))

const STEPS = [60, 120, 300, 600, 900, 1800, 3600, 7200, 10_800, 14_400, 21_600, 43_200]

/** Round local times inside the view, at most `most` of them. */
export function timeTicks(from: number, to: number, most: number): number[] {
  const step = STEPS.find((size) => (to - from) / size <= most) ?? 86_400
  const zone = new Date(from * 1000).getTimezoneOffset() * 60
  const ticks: number[] = []
  for (let at = Math.ceil((from - zone) / step) * step + zone; at <= to; at += step) ticks.push(at)
  return ticks
}

export function nearest(points: Point[], at: number): Point | undefined {
  let best: Point | undefined
  for (const point of points) if (!best || Math.abs(point[0] - at) < Math.abs(best[0] - at)) best = point
  return best
}
