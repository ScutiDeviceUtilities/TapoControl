<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{ label: string; /** `null`: not known. */ share: number | null; shape?: 'ring' | 'gauge'; color?: string }>(), { shape: 'ring', color: 'var(--chart-1)' })
const filled = computed(() => Math.min(1, Math.max(0, props.share ?? 0)) * 100)
const PATHS = { ring: 'M50 8A42 42 0 1 1 49.99 8', gauge: 'M8 50A42 42 0 0 1 92 50' }
</script>

<template>
  <div class="mini-ring" :class="shape">
    <svg :viewBox="shape === 'ring' ? '0 0 100 100' : '0 0 100 54'" role="img" :aria-label="label">
      <path class="track" :d="PATHS[shape]" />
      <path v-if="filled" class="fill" :d="PATHS[shape]" pathLength="100" :stroke-dasharray="`${filled} 200`" :style="{ stroke: color }" />
    </svg>
    <div v-if="$slots.default" class="middle number"><slot /></div>
  </div>
</template>

<style scoped>
.mini-ring { position: relative; width: 104px; max-width: 100%; }
.gauge { width: 144px; }
svg { display: block; }
path { fill: none; stroke-width: 10; }
.track { stroke: var(--free); }
.fill { transition: stroke-dasharray .25s ease; }
.middle { position: absolute; inset: 0; display: grid; place-content: center; justify-items: center; font-weight: 600; }
.gauge .middle { align-content: end; }
</style>
