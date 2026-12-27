<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import AppDialog from './AppDialog.vue'
import type { Slide } from './CarouselStrip.vue'
import Icon from './Icon.vue'

const props = defineProps<{ slides: Slide[] }>()
const open = defineModel<boolean>('open', { required: true })
const index = defineModel<number>('index', { required: true })
const emit = defineEmits<{ close: [] }>()

const titleId = useId()
const slide = computed(() => props.slides[index.value])
const described = computed(() => props.slides.some((slide) => slide.description))
const way = ref(1)
function move(by: number) {
  way.value = by
  index.value = (index.value + by + props.slides.length) % props.slides.length
}

const SWIPE = 40
let from = 0
function onRelease(event: PointerEvent) {
  const by = event.clientX - from
  if (event.pointerType === 'touch' && props.slides.length > 1 && Math.abs(by) > SWIPE) move(by < 0 ? 1 : -1)
}

function onKeydown(event: KeyboardEvent) {
  if (props.slides.length < 2 || !['ArrowLeft', 'ArrowRight'].includes(event.key)) return
  event.preventDefault()
  move(event.key === 'ArrowLeft' ? -1 : 1)
}
</script>

<template>
  <AppDialog v-model:open="open" :labelledby="titleId" data-size="xlarge" @keydown="onKeydown" @close="emit('close')">
    <div class="row">
      <h2 :id="titleId" class="grow" aria-live="polite">{{ slide?.name }}</h2>
      <button class="icon-button modal-close" type="button" data-close autofocus aria-label="Close" title="Close" @click="open = false"><Icon name="close" /></button>
    </div>
    <div class="stage" :style="{ '--way': way }" @pointerdown="from = $event.clientX" @pointerup="onRelease">
      <Transition name="slide"><img v-if="slide" :key="index" :src="slide.src" :alt="slide.alt ?? slide.name"></Transition>
      <template v-if="slides.length > 1">
        <button class="icon-button side back" type="button" tabindex="-1" aria-label="Previous picture" title="Previous" @click="move(-1)"><Icon name="chevron" /></button>
        <button class="icon-button side next" type="button" tabindex="-1" aria-label="Next picture" title="Next" @click="move(1)"><Icon name="chevron" /></button>
      </template>
    </div>
    <div v-if="described" class="about">
      <p v-for="(item, n) in slides" :key="n" :class="{ current: n === index }">{{ item.description }}</p>
    </div>
    <nav v-if="slides.length > 1" class="pager" aria-label="Pictures">
      <button class="secondary back" type="button" @click="move(-1)"><Icon name="chevron" />Previous</button>
      <span class="muted small number">{{ index + 1 }} of {{ slides.length }}</span>
      <button class="secondary" type="button" @click="move(1)">Next<Icon name="chevron" /></button>
    </nav>
  </AppDialog>
</template>

<style scoped>
.stage { position: relative; touch-action: pan-y pinch-zoom; flex: 1; min-height: 0; margin-block: 16px; overflow: hidden; }
.stage img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
.slide-enter-active, .slide-leave-active { transition: transform .38s cubic-bezier(.2, .8, .3, 1); }
.slide-enter-from { transform: translateX(calc(100% * var(--way))); }
.slide-leave-to { transform: translateX(calc(-100% * var(--way))); }

.side { position: absolute; inset-block: 0; z-index: 1; width: 44px; height: 44px; margin-block: auto; background: var(--panel); color: var(--text); opacity: 0; transition: opacity .15s, background .15s; }
.side:is(:hover, :focus-visible) { opacity: 1; }
.side::before { content: ""; position: absolute; inset: -100vh -12px; }
.side.back { left: 12px; }
.side.next { right: 12px; }
@media (hover: none) { .side { display: none; } }
.back .icon { transform: rotate(180deg); }

/* All texts share one cell, so the picture keeps its size from slide to slide. */
.about { display: grid; flex: none; max-height: 25%; margin-block-end: 16px; overflow-y: auto; scrollbar-gutter: stable both-edges; }
.about p { grid-area: 1 / 1; margin: 0; color: var(--muted); text-align: center; overflow-wrap: anywhere; }
.about p:not(.current) { visibility: hidden; }
.pager button { display: inline-flex; align-items: center; gap: 6px; }
</style>
