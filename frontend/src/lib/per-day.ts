export interface Day { date: Date; value: number }

/** `times` are Unix seconds; the result has the oldest day first. */
export function perDay(times: number[], length: number, now = new Date()): Day[] {
  const days = Array.from({ length }, (_, index) => ({ date: new Date(now.getFullYear(), now.getMonth(), now.getDate() - length + 1 + index), value: 0 }))
  const byDate = new Map(days.map((day) => [day.date.toDateString(), day]))
  for (const time of times) {
    const day = byDate.get(new Date(time * 1000).toDateString())
    if (day) day.value++
  }
  return days
}
