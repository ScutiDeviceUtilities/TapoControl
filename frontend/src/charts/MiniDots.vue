<script setup lang="ts">
import { computed } from 'vue'
import Icon from '../ui/Icon.vue'

const props = withDefaults(defineProps<{ label: string; count: number; total?: number; columns?: number; icon?: string; color?: string }>(), { total: 10, columns: 10, color: 'var(--chart-1)' })
const dots = computed(() => Math.min(100, Math.max(0, Math.round(props.total))))
</script>

<template>
  <div class="mini-dots" role="img" :aria-label="label" :style="{ '--columns': columns, '--color': color }">
    <span v-for="n in dots" :key="n" :class="{ on: n <= count, dot: !icon }"><Icon v-if="icon" :name="icon" /></span>
  </div>
</template>

<style scoped>
.mini-dots { display: grid; grid-template-columns: repeat(var(--columns), minmax(0, 18px)); gap: 6px; width: 100%; color: var(--chart-bar); }
.dot { aspect-ratio: 1; border: 2px solid var(--chart-bar); border-radius: 50%; }
.on { color: var(--color); }
.dot.on { border-color: var(--color); background: var(--color); }
span:not(.dot, .on) { opacity: .45; }
</style>
