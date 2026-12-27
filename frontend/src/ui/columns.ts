export interface Column<T> {
  id: string
  label: string
  text: (row: T) => string | number
  /** Least room in px. The first column, and one that grows, also share what is left. */
  width: number
  grow?: boolean
}

/** Columns stand in order of importance, so the last ones go first. Without a known room all stay. */
export function columnsThatFit<C extends { width: number }>(columns: C[], room: number): C[] {
  if (!room) return columns
  let used = 0
  const end = columns.findIndex((column) => (used += column.width) > room)
  return end < 0 ? columns : columns.slice(0, Math.max(1, end))
}
