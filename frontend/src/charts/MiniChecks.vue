<script setup lang="ts">
import { onBeforeUnmount } from 'vue'
import { hideTip, leaveTip, showTip } from '../ui/tip'
import type { Check } from './series'

/** A worse state is also taller, so the colour is never alone. */
defineProps<{ label: string; checks: Check[] }>()
onBeforeUnmount(hideTip)
</script>

<template>
  <div class="mini-checks" role="img" :aria-label="label" @pointerleave="leaveTip">
    <span v-for="(check, index) in checks" :key="index" @pointerenter="showTip($event.currentTarget as HTMLElement, check.text)"><i :class="check.state" /></span>
  </div>
</template>

<style scoped>
.mini-checks { display: flex; width: 100%; height: 40px; }
span { display: flex; flex: 1; align-items: flex-end; min-width: 0; padding-inline: 1px; }
i { width: 100%; height: 55%; border-radius: var(--radius); background: var(--free); }
.ok { background: var(--chart-3); }
.slow { height: 78%; background: var(--chart-4); }
.failed { height: 100%; background: var(--chart-bad); }
span:hover i { outline: 2px solid var(--text); }
</style>
