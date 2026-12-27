<script setup lang="ts">
import { computed } from 'vue'
import { traceOf } from './trace'

const props = withDefaults(defineProps<{ label: string; values: (number | null)[]; kind?: 'line' | 'area' | 'columns'; color?: string }>(), { kind: 'area', color: 'var(--chart-1)' })
const trace = computed(() => traceOf(props.values, props.kind === 'area'))
const top = computed(() => Math.max(0, ...props.values.map((value) => value ?? 0)) || 1)
const height = (value: number | null) => `${Math.max(0, value ?? 0) / top.value * 100}%`
</script>

<template>
  <div class="mini-trend" role="img" :aria-label="label" :style="{ '--color': color }">
    <div v-if="kind === 'columns'" class="columns"><i v-for="(value, index) in values" :key="index" :class="{ last: index === values.length - 1 }" :style="{ height: height(value) }" /></div>
    <div v-else class="plot">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none">
        <path v-if="kind === 'area'" class="area" :d="trace.area" />
        <path class="line" :d="trace.line" vector-effect="non-scaling-stroke" />
      </svg>
      <i v-if="trace.last" class="end" :style="{ left: `${trace.last.x}%`, top: `${trace.last.y}%` }" />
    </div>
  </div>
</template>

<style scoped>
.mini-trend { width: 100%; height: 64px; }
.plot { position: relative; height: calc(100% - 10px); margin: 5px; }
svg { position: absolute; inset: 0; display: block; width: 100%; height: 100%; overflow: visible; }
.line { fill: none; stroke: var(--color); stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.area { fill: color-mix(in srgb, var(--color) 18%, transparent); }
.end { position: absolute; width: 10px; height: 10px; border: 2px solid var(--surface); border-radius: 50%; background: var(--color); transform: translate(-50%, -50%); }
.columns { display: flex; align-items: flex-end; gap: 2px; height: 100%; }
.columns i { flex: 1; min-width: 0; max-width: 24px; min-height: 2px; border-radius: var(--radius) var(--radius) 0 0; background: var(--chart-bar); }
.columns .last { background: var(--color); }
</style>
