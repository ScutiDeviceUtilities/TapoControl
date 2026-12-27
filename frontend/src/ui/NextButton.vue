<script setup lang="ts">
import { ref } from 'vue'
import type { RouteLocationRaw } from 'vue-router'
import Icon from './Icon.vue'

defineProps<{ to: RouteLocationRaw }>()
const sliding = ref(false)
</script>

<template>
  <RouterLink class="primary next-button" :class="{ sliding }" :to="to" @pointerenter="sliding = true" @focus="sliding = true" @animationend="sliding = false" @animationcancel="sliding = false">
    <slot />
    <span class="next-arrows" aria-hidden="true"><Icon v-for="n in 3" :key="n" name="chevron" /></span>
  </RouterLink>
</template>
