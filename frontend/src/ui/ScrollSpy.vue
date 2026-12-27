<script setup lang="ts">
import { ref } from 'vue'
import { useStrip } from './useStrip'

/** Each section is the slot named after its id. */
const props = defineProps<{ label: string; sections: { id: string; title: string }[] }>()
const view = ref<HTMLElement>()
const current = ref(props.sections[0]?.id)
const strip = ref<HTMLElement>()
useStrip(strip, () => current.value)
// A pressed section stays marked until the reader scrolls: one near the end may never reach the top.
let pressed = false
const release = () => { pressed = false }
const parts = () => [...view.value!.querySelectorAll<HTMLElement>(':scope > section')]

function onScroll() {
  if (pressed) return
  const { scrollTop, clientHeight, scrollHeight } = view.value!
  const atEnd = scrollTop + clientHeight >= scrollHeight - 2
  const index = atEnd ? props.sections.length - 1 : parts().findLastIndex((part) => part.offsetTop <= scrollTop + 32)
  current.value = props.sections[Math.max(0, index)].id
}
// Buttons, not #links: the address after # belongs to the router.
function show(index: number) {
  pressed = true
  current.value = props.sections[index].id
  view.value!.scrollTo({ top: parts()[index].offsetTop, behavior: 'smooth' })
}
</script>

<template>
  <div class="spy">
    <nav ref="strip" class="list" :aria-label="label">
      <button v-for="(section, index) in sections" :key="section.id" type="button" :aria-current="section.id === current ? 'location' : undefined" @click="show(index)">{{ section.title }}</button>
    </nav>
    <div ref="view" class="view" tabindex="0" role="region" :aria-label="label" @scroll.passive="onScroll" @wheel.passive="release" @pointerdown="release" @keydown="release">
      <section v-for="section in sections" :key="section.id"><h4>{{ section.title }}</h4><slot :name="section.id" /></section>
    </div>
  </div>
</template>

<style scoped>
.spy { display: grid; grid-template-columns: minmax(96px, 160px) minmax(0, 1fr); gap: 16px; min-height: 240px; }
/* The list sets the height, never the text. */
.view { contain: size; position: relative; display: grid; align-content: start; gap: 16px; overflow-y: auto; scrollbar-gutter: stable; }
.view h4 { margin: 0 0 4px; font-size: 13px; }
.list { align-self: start; }
@media (max-width: 767px) {
  .spy { grid-template-columns: minmax(0, 1fr); grid-template-rows: auto 280px; gap: 12px; }
  .list { position: relative; display: flex; gap: 4px; overflow-x: auto; scrollbar-width: none; }
  .list::-webkit-scrollbar { display: none; }
  .list > button { flex: none; padding: 4px 14px; }
  .view h4 { font-size: 15px; }
}
</style>
