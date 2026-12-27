<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'
import { axis } from './series'
import { axisRoom, bridgesOf, nearest, runsOf, timeLimits, timeTicks } from './chart-window'
import type { Point } from './chart-window'
import { usePan, useSize } from './usePan'

/** Times are Unix seconds. Estimates fill the gaps between points; the forecast goes on from the last one. */
export interface TimeLine { id: string; name: string; color: string; points: Point[]; estimates: Point[]; forecast: Point[] }

const props = withDefaults(defineProps<{
  label: string
  lines: TimeLine[]
  /** Seconds in view. */
  span: number
  /** Usual seconds between two points. */
  interval: number
  format: (value: number) => string
  /** The axis never ends below this. */
  least?: number
}>(), { least: 10 })

const RIGHT = 12, TOP = 28, BOTTOM = 26, GAP = 2.5
const clip = useId()
const box = ref<HTMLElement>()
const size = useSize(box)
const left = ref(56)
const plot = computed(() => Math.max(1, size.value.width - left.value - RIGHT))

const now = ref(Date.now() / 1000)
watch(() => props.lines, () => { now.value = Date.now() / 1000 })
const last = computed(() => Math.max(now.value, ...props.lines.map(({ forecast }) => forecast.at(-1)?.[0] ?? 0)))
const limits = computed(() => {
  const firsts = props.lines.flatMap(({ points }) => points.length ? [points[0][0]] : [])
  return timeLimits(firsts.length ? Math.min(...firsts) : undefined, last.value, props.span)
})
const { held, end, drag, canMove, live, down, track, up, wheel, key } = usePan(() => limits.value, () => props.span, () => props.span / plot.value)
watch(() => props.span, live)

const start = computed(() => end.value - props.span)
const inView = ([at]: Point) => at >= start.value && at <= end.value
const visible = computed(() => props.lines.map(({ points, forecast }) => [...points, ...forecast].filter(inView)))
const values = computed(() => axis(Math.max(props.least, ...visible.value.flat().map(([, value]) => value))))
watch(values, (all) => { left.value = axisRoom(all.map(props.format)) }, { immediate: true })
const x = (at: number) => left.value + (at - start.value) / props.span * plot.value
const y = (value: number) => TOP + (1 - value / values.value.at(-1)!) * (size.value.height - TOP - BOTTOM)
const path = (points: Point[]) => points.map(([at, value], index) => `${index ? 'L' : 'M'}${x(at).toFixed(1)} ${y(value).toFixed(1)}`).join('')

const drawn = computed(() => props.lines.map(({ id, color, points, estimates, forecast }) => {
  const runs = runsOf(points, GAP * props.interval)
  const ahead: Point[] = forecast.length ? [...points.slice(-1), ...forecast] : []
  return {
    id, color,
    solid: runs.filter((run) => run.length > 1).map(path).join(''),
    dashed: [...bridgesOf(runs, estimates), ahead].map(path).join(''),
    // A reading between two gaps has no line to show it.
    alone: runs.filter((run) => run.length === 1).map(([point]) => point).filter(inView),
  }
}))
const ahead = computed(() => props.lines.some(({ forecast }) => forecast.length))
const clock = (at: number, exact = false) => new Date(at * 1000).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit', second: exact ? '2-digit' : undefined })
const ticks = computed(() => timeTicks(start.value, end.value, Math.max(2, plot.value / 80)).filter((at) => x(at) < size.value.width - 28))

const pointer = ref<number | null>(null)
const tip = computed(() => {
  if (pointer.value === null || drag.value) return null
  const wanted = start.value + (pointer.value - left.value) / plot.value * props.span
  const reach = (at: number) => at > now.value ? props.span / 24 : GAP * props.interval
  const at = nearest(visible.value.flatMap((points) => { const near = nearest(points, wanted); return near ? [near] : [] }), wanted)?.[0]
  if (at === undefined || Math.abs(at - wanted) > Math.max(reach(at), props.span / 60)) return null
  const rows = props.lines.flatMap(({ id, name, color }, index) => {
    const point = nearest(visible.value[index], at)
    return point && Math.abs(point[0] - at) <= reach(at) ? [{ id, name, color, left: x(point[0]), top: y(point[1]), text: props.format(point[1]) }] : []
  })
  return { left: x(at), flip: x(at) > size.value.width / 2, title: `${clock(at, props.interval < 60)}${at > now.value ? ' · forecast' : ''}`, rows }
})
function point(event: PointerEvent) {
  if (!track(event)) pointer.value = event.clientX - box.value!.getBoundingClientRect().left
}
const latest = computed(() => props.lines.flatMap(({ name, points }) => points.length ? [`${name} ${props.format(points.at(-1)![1])}`] : []).join(', '))
</script>

<template>
  <div ref="box" class="time-chart moving-chart" :class="{ movable: canMove, dragging: drag }" tabindex="0" role="group"
    :aria-label="`${label}. Latest: ${latest || 'no readings yet'}.${canMove ? ' The left and right arrow keys move through time, End returns to now.' : ''}`"
    @pointerdown="down" @pointermove="point" @pointerup="up" @pointercancel="up" @pointerleave="pointer = null" @dblclick="live" @wheel="wheel" @keydown.self="key">
    <svg :width="size.width" :height="size.height" aria-hidden="true">
      <clipPath :id="clip"><rect :x="left" y="0" :width="plot" :height="size.height" /></clipPath>
      <g v-for="value in values" :key="value">
        <line class="grid" :x1="left" :x2="size.width - RIGHT" :y1="y(value)" :y2="y(value)" />
        <text :x="left - 8" :y="y(value) + 4" text-anchor="end">{{ format(value) }}</text>
      </g>
      <text v-for="tick in ticks" :key="tick" :x="x(tick)" :y="size.height - 6" text-anchor="middle">{{ clock(tick) }}</text>
      <template v-if="ahead && now >= start && now <= end">
        <line class="now" :x1="x(now)" :x2="x(now)" :y1="TOP" :y2="size.height - BOTTOM" />
        <text :x="x(now)" :y="TOP - 8" text-anchor="middle">Now</text>
      </template>
      <line v-if="tip" class="cross" :x1="tip.left" :x2="tip.left" :y1="TOP" :y2="size.height - BOTTOM" />
      <g :clip-path="`url(#${clip})`">
        <g v-for="line in drawn" :key="line.id" :style="{ stroke: line.color, fill: line.color }">
          <path class="trace" :d="line.solid" />
          <path class="trace guess" :d="line.dashed" />
          <circle v-for="dot in line.alone" :key="dot[0]" :cx="x(dot[0])" :cy="y(dot[1])" r="3" stroke="none" />
        </g>
      </g>
      <template v-if="tip"><circle v-for="row in tip.rows" :key="row.id" class="mark" :cx="row.left" :cy="row.top" r="5" :style="{ fill: row.color }" /></template>
    </svg>
    <button v-if="held !== null" class="secondary chart-live small" type="button" @pointerdown.stop @dblclick.stop @click="live">Back to now</button>
    <div v-if="tip" class="chart-tip small" :class="{ flip: tip.flip }" role="status" :style="{ left: `${tip.left}px` }">
      <span class="muted">{{ tip.title }}</span>
      <span v-for="row in tip.rows" :key="row.id"><i :style="{ background: row.color }" /><strong>{{ row.text }}</strong> {{ row.name }}</span>
    </div>
  </div>
</template>
