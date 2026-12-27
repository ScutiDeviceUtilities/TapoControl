import { COLORS } from '../charts/series'

const NONE = 'No data'

export const watts = (value: number | null) => value === null ? NONE : `${value < 100 ? +value.toFixed(1) : Math.round(value)} W`
/** Below 0.1 kWh in Wh: two decimals of a kWh would show different values as the same. */
export const energy = (wh: number | null) => wh === null ? NONE : wh < 100 ? `${+wh.toFixed(1)} Wh` : `${(wh / 1000).toFixed(2)} kWh`
export const money = (value: number) => value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
export const hoursOn = (minutes: number) => `${Math.floor(minutes / 60)} h ${minutes % 60} min`
export const clock = (seconds: number) => new Date(seconds * 1000).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })

/** The sum of all plugs has no place. After the sixth, plugs share grey: a repeated colour would look like the same plug. */
export const plugColor = (place: number | null) => place === null ? 'var(--text)' : COLORS[place] ?? 'var(--chart-bar)'
