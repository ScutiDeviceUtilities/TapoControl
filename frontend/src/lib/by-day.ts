function title(seconds: number, now: Date): string {
  const date = new Date(seconds * 1000).toDateString()
  if (date === now.toDateString()) return 'Today'
  if (date === new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1).toDateString()) return 'Yesterday'
  return new Date(seconds * 1000).toLocaleDateString(undefined, { dateStyle: 'medium' })
}

/** `time` gives Unix seconds. The rows come newest first. */
export function byDay<T>(rows: T[], time: (row: T) => number, now = new Date()): { title: string; rows: T[] }[] {
  const days: { title: string; rows: T[] }[] = []
  for (const row of rows) {
    const name = title(time(row), now)
    if (days.at(-1)?.title === name) days.at(-1)!.rows.push(row)
    else days.push({ title: name, rows: [row] })
  }
  return days
}
