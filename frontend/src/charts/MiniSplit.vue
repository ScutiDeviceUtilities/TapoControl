<script setup lang="ts">
import { computed } from 'vue'
import { part } from '../lib/figures'
import { sum } from './series'
import type { Slice } from './series'

const props = defineProps<{ label: string; slices: Slice[] }>()
const total = computed(() => sum(props.slices.map((slice) => slice.value)))
</script>

<template>
  <div class="mini-split" role="group" :aria-label="label">
    <div class="bar" aria-hidden="true"><i v-for="slice in slices.filter(({ value }) => value > 0)" :key="slice.name" :style="{ flexGrow: slice.value / total, background: slice.color }" /></div>
    <ul class="chart-legend small">
      <li v-for="slice in slices" :key="slice.name"><i :style="{ background: slice.color }" />{{ slice.name }} <span class="number">{{ part(slice.value, total) }}</span></li>
    </ul>
  </div>
</template>

<style scoped>
.mini-split { display: grid; gap: 10px; width: 100%; min-width: 0; }
.bar { display: flex; gap: 2px; height: 14px; border-radius: var(--radius); background: var(--free); overflow: hidden; }
.bar:has(i) { background: none; }
.bar i { flex: 0 1 0; min-width: 2px; transition: flex-grow .25s ease; }
</style>
