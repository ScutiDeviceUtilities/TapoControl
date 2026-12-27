<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { axis, sum, thinned } from './series'
import type { Series } from './series'
import { axisRoom, columnLimits } from './chart-window'
import { usePan, useSize } from './usePan'

const props = defineProps<{
  label: string
  /** One stacked part per series; a `null` is a gap. */
  series: Series[]
  /** Short names below the columns. */
  ticks: string[]
  /** Full names. */
  labels: string[]
  /** Columns from this one on are a forecast. */
  known: number
  /** Columns in view. */
  size: number
  format: (value: number) => string
}>()

const RIGHT = 12, TOP = 28, BOTTOM = 26, GAP = 2, THICK = 28
const box = ref<HTMLElement>()
const area = useSize(box)
const totals = computed(() => props.labels.map((_, index) => sum(props.series.map(({ values }) => values[index] ?? null))))
const values = computed(() => axis(Math.max(...totals.value, 0) || 1))
const left = computed(() => axisRoom(values.value.map(props.format)))
const count = computed(() => Math.max(1, Math.min(props.size, props.labels.length)))
const slot = computed(() => Math.max(1, area.value.width - left.value - RIGHT) / count.value)
const { held, end, drag, canMove, live, down, track, up, wheel, key } = usePan(() => columnLimits(props.labels.length, count.value), () => count.value, () => 1 / slot.value)
watch(() => props.size, live)
const start = computed(() => Math.round(end.value) - count.value)
const shown = computed(() => props.labels.slice(start.value, start.value + count.value).map((_, place) => start.value + place))

const x = (index: number) => left.value + (index - start.value + .5) * slot.value
const y = (value: number) => TOP + (1 - value / values.value.at(-1)!) * (area.value.height - TOP - BOTTOM)
const names = computed(() => thinned(props.ticks.slice(start.value, start.value + count.value), 64 / slot.value))

const columns = computed(() => shown.value.flatMap((index) => {
  const thick = Math.min(THICK, Math.max(2, slot.value * .7))
  const parts = props.series.map(({ color, values: all }) => ({ color, value: all[index] ?? 0 })).filter(({ value }) => value > 0)
  let base = 0
  return parts.map(({ color, value }, place) => {
    const low = y(base) - (place ? GAP : 0), high = Math.min(y(base += value), low - 1)
    const from = x(index) - thick / 2, round = place === parts.length - 1 ? Math.min(6, thick / 2, low - high) : 0
    return { index, color, forecast: index >= props.known, path: `M${from} ${low}V${high + round}q0 ${-round} ${round} ${-round}h${thick - 2 * round}q${round} 0 ${round} ${round}V${low}z` }
  })
}))

const at = ref<number | null>(null)
const tip = computed(() => {
  const index = at.value
  if (index === null || drag.value || !shown.value.includes(index)) return null
  const rows = props.series.map(({ name, color, values: all }) => ({ name, color, value: all[index] ?? null }))
  return {
    index, left: x(index), flip: x(index) > area.value.width / 2, rows,
    title: `${props.labels[index]}${index >= props.known ? ' · forecast' : ''}`,
    total: rows.length > 1 ? props.format(totals.value[index]) : '',
  }
})
function point(event: PointerEvent) {
  if (track(event)) return
  const place = Math.floor((event.clientX - box.value!.getBoundingClientRect().left - left.value) / slot.value)
  at.value = place >= 0 && place < count.value ? start.value + place : null
}
const latest = computed(() => props.known ? `${props.labels[props.known - 1]}: ${props.format(totals.value[props.known - 1])}` : 'no data yet')
</script>

<template>
  <div ref="box" class="time-chart moving-chart" :class="{ movable: canMove, dragging: drag }" tabindex="0" role="group"
    :aria-label="`${label}. ${latest}.${canMove ? ' The left and right arrow keys move through time.' : ''}`"
    @pointerdown="down" @pointermove="point" @pointerup="up" @pointercancel="up" @pointerleave="at = null" @dblclick="live" @wheel="wheel" @keydown.self="key">
    <svg :width="area.width" :height="area.height" aria-hidden="true">
      <g v-for="value in values" :key="value">
        <line class="grid" :x1="left" :x2="area.width - RIGHT" :y1="y(value)" :y2="y(value)" />
        <text :x="left - 8" :y="y(value) + 4" text-anchor="end">{{ format(value) }}</text>
      </g>
      <text v-for="name in names" :key="name.at" :x="x(start + name.at)" :y="area.height - 6" text-anchor="middle">{{ name.text }}</text>
      <path v-for="(part, place) in columns" :key="place" class="column" :class="{ forecast: part.forecast, dim: tip && tip.index !== part.index }" :d="part.path" :style="{ '--color': part.color }" />
    </svg>
    <button v-if="held !== null" class="secondary chart-live small" type="button" @pointerdown.stop @dblclick.stop @click="live">Back to newest</button>
    <div v-if="tip" class="chart-tip small" :class="{ flip: tip.flip }" role="status" :style="{ left: `${tip.left}px` }">
      <span class="muted">{{ tip.title }}</span>
      <span v-for="row in tip.rows" :key="row.name"><i :style="{ background: row.color }" /><strong>{{ row.value === null ? 'No data' : format(row.value) }}</strong> {{ row.name }}</span>
      <span v-if="tip.total"><i /><strong>{{ tip.total }}</strong> Total</span>
    </div>
  </div>
</template>
