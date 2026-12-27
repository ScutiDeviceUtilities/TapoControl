<script setup lang="ts">
import { useId } from 'vue'
import TabList from './TabList.vue'

/** Each panel is the slot named after its tab id. */
withDefaults(defineProps<{
  label: string
  tabs: { id: string; label: string; icon?: string; disabled?: boolean }[]
  show?: 'auto' | 'label' | 'icon' | 'both'
  iconSide?: 'left' | 'right'
}>(), { show: 'auto', iconSide: 'left' })
const current = defineModel<string>({ required: true })
const panel = useId()
</script>

<template>
  <div class="tab-set">
    <TabList v-model="current" :label="label" :panel="panel" :tabs="tabs" :show="show" :icon-side="iconSide" />
    <div :id="panel" role="tabpanel" :aria-labelledby="`${panel}-${current}`" tabindex="0"><slot :name="current" /></div>
  </div>
</template>

<style scoped>
.tab-set { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }
</style>
