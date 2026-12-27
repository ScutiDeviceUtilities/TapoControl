<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'

/** Hidden from screen readers, so the name stands beside it. */
const props = withDefaults(defineProps<{ name: string; src?: string; size?: 'small' | 'medium' | 'large' }>(), { size: 'medium' })
const broken = ref(false)
watch(() => props.src, () => { broken.value = false })
const initials = computed(() => {
  const words = props.name.trim().split(/\s+/)
  return [words[0], words.length > 1 ? words.at(-1) : ''].map((word) => [...word ?? ''][0] ?? '').join('').toUpperCase()
})
</script>

<template>
  <div class="avatar" :data-size="size" aria-hidden="true">
    <img v-if="src && !broken" :src="src" alt="" @error="broken = true">
    <template v-else-if="initials">{{ initials }}</template>
    <Icon v-else name="user" />
  </div>
</template>

<style scoped>
.avatar { display: grid; place-items: center; flex: none; width: 40px; height: 40px; border-radius: 50%; background: var(--accent-soft); color: var(--accent); font-size: 15px; font-weight: 600; line-height: 1; overflow: hidden; }
.avatar[data-size=small] { width: 24px; height: 24px; font-size: 10px; }
.avatar[data-size=large] { width: 80px; height: 80px; font-size: 28px; }
.avatar .icon { width: 50%; height: 50%; color: inherit; }
img { width: 100%; height: 100%; object-fit: cover; }
</style>
