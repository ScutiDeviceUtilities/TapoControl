<script setup lang="ts">
import Icon from '../ui/Icon.vue'
import { narrow } from '../ui/narrow'
import PhoneHead from './PhoneHead.vue'

defineProps<{ title: string; back?: string }>()
</script>

<template>
  <template v-if="narrow">
    <h2 class="sr-only">{{ title }}</h2>
    <PhoneHead :title="title" :back="back"><slot /></PhoneHead>
  </template>
  <header v-else class="row page-head">
    <RouterLink v-if="back" class="icon-button back" :to="back" aria-label="Back" title="Back"><Icon name="chevron" /></RouterLink>
    <h2 class="grow">{{ title }}</h2>
    <slot />
  </header>
</template>

<style scoped>
.page-head { flex: none; min-height: 36px; }
.back { rotate: 180deg; }
</style>
