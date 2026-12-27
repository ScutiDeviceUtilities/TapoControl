<script setup lang="ts">
import { computed, onBeforeUnmount } from 'vue'
import type { Day } from '../lib/per-day'
import { hideTip, leaveTip, showTip } from './tip'

const props = defineProps<{ label: string; days?: Day[] }>()

const PLACEHOLDER = [40, 65, 50, 80, 45, 60, 90, 70, 55, 95, 60, 45, 70, 50]
const format = new Intl.DateTimeFormat(undefined, { weekday: 'short', day: 'numeric', month: 'short' })
const top = computed(() => Math.max(1, ...props.days?.map((day) => day.value) ?? []))
const peak = computed(() => props.days?.findIndex((day) => day.value === top.value))
const text = (day: Day) => `${format.format(day.date)}: ${day.value}`
onBeforeUnmount(hideTip)
</script>

<template>
  <div v-if="!days" class="bars" aria-hidden="true">
    <div v-for="(height, index) in PLACEHOLDER" :key="index" class="day"><span class="track"><span class="bar skeleton" :style="{ height: `${height}%` }" /></span><span class="date">&nbsp;</span></div>
  </div>
  <ol v-else class="bars" :aria-label="label" @pointerleave="leaveTip">
    <li v-for="(day, index) in days" :key="day.date.getTime()" class="day" @pointerenter="showTip($event.currentTarget as HTMLElement, text(day))">
      <span class="track" aria-hidden="true">
        <span v-if="index === peak" class="peak">{{ day.value }}</span>
        <span class="bar" :style="{ height: `${day.value / top * 100}%` }" />
      </span>
      <span class="date" aria-hidden="true">{{ day.date.getDate() }}</span>
      <span class="sr-only">{{ text(day) }}</span>
    </li>
  </ol>
</template>

<style scoped>
.bars { display: flex; min-width: 0; height: 100%; margin: 0; padding: 0; list-style: none; }
.day { position: relative; display: flex; flex-direction: column; flex: 1; min-width: 0; }
.track { display: flex; flex: 1; flex-direction: column; justify-content: flex-end; align-items: center; min-height: 0; padding: 20px clamp(1px, 8%, 6px) 0; border-bottom: 1px solid var(--edge); }
.bar { width: 100%; max-width: 40px; min-height: 0; border-radius: var(--radius) var(--radius) 0 0; background: var(--accent); transition: background-color .12s, height .3s ease; }
.bar.skeleton { background: var(--edge); }
.day:hover .bar:not(.skeleton) { background: var(--accent-hover); }
.peak { font-size: 12px; font-weight: 600; line-height: 20px; margin-block-start: -20px; }
.date { padding-block-start: 4px; color: var(--muted); font-size: 12px; font-variant-numeric: tabular-nums; text-align: center; }
.day:last-child .date { color: var(--text); font-weight: 600; }
</style>
