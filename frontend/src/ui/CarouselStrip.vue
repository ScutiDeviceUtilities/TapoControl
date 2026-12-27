<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'
import CarouselPreview from './CarouselPreview.vue'
import Icon from './Icon.vue'

/** Without `slides`, give `count` and the slot, which gets the `index`. */
export interface Slide { src: string; name: string; alt?: string; description?: string }
const props = defineProps<{
  label: string
  slides?: Slide[]
  count?: number
  nameOver?: boolean
  nameOnHover?: boolean
}>()
const count = computed(() => props.slides?.length ?? props.count ?? 0)
const SLIDE_MS = 380
const DRAG_START = 4
const DRAG_SHARE = 0.15

const track = ref<HTMLElement>()
const current = ref(0)
const dragging = ref(false)
let frame = 0
let target: number | undefined
let grab: { id: number; x: number; left: number; index: number } | undefined
let dragged = false

function onScroll() {
  if (!track.value) return
  const { scrollLeft, clientWidth } = track.value
  current.value = Math.round(scrollLeft / clientWidth)
}
function stop() {
  cancelAnimationFrame(frame)
  target = undefined
  if (track.value) track.value.style.scrollSnapType = ''
}
onBeforeUnmount(stop)

// Not scrollTo({ behavior: 'smooth' }): browsers jump there when the system's animations are off.
function slideTo(index: number) {
  stop()
  const box = track.value!
  const from = box.scrollLeft
  const way = box.clientWidth * index - from
  const begin = performance.now()
  target = index
  box.style.scrollSnapType = 'none'
  const step = (now: number) => {
    const part = Math.min(1, Math.max(0, now - begin) / SLIDE_MS)
    box.scrollLeft = from + way * (1 - (1 - part) ** 3)
    if (part < 1) frame = requestAnimationFrame(step)
    else stop()
  }
  frame = requestAnimationFrame(step)
}
const show = (index: number) => slideTo((index + count.value) % count.value)
const move = (by: number) => show((target ?? current.value) + by)

const preview = ref(false)
function jump(index: number) {
  stop()
  track.value!.scrollLeft = track.value!.clientWidth * index
  current.value = index
}
// The preview may end on another slide than the one that opened it.
async function onPreviewClose() {
  await nextTick()
  track.value?.querySelector<HTMLElement>('.slide:not([inert]) .picture')?.focus({ preventScroll: true })
}

function onKeydown(event: KeyboardEvent) {
  if (event.target !== track.value || !['ArrowLeft', 'ArrowRight'].includes(event.key)) return
  event.preventDefault()
  move(event.key === 'ArrowLeft' ? -1 : 1)
}

// A finger already scrolls the track; the mouse and pen need this.
function onPointerdown(event: PointerEvent) {
  const index = target ?? current.value
  stop()
  dragged = false
  if (event.pointerType === 'touch' || event.button !== 0 || count.value < 2) return
  track.value!.style.scrollSnapType = 'none'
  grab = { id: event.pointerId, x: event.clientX, left: track.value!.scrollLeft, index }
}
function onPointermove(event: PointerEvent) {
  if (event.pointerId !== grab?.id) return
  const way = event.clientX - grab.x
  if (!dragging.value) {
    if (Math.abs(way) < DRAG_START) return
    dragging.value = dragged = true
    track.value!.setPointerCapture(event.pointerId)
  }
  track.value!.scrollLeft = grab.left - way
}
function onRelease(event: PointerEvent) {
  if (event.pointerId !== grab?.id) return
  const { index, x } = grab
  const way = event.clientX - x
  const far = dragging.value && event.type === 'pointerup' && Math.abs(way) > track.value!.clientWidth * DRAG_SHARE
  grab = undefined
  dragging.value = false
  slideTo(Math.min(count.value - 1, Math.max(0, index - (far ? Math.sign(way) : 0))))
}
// The end of a drag is not a press on what lies under the pointer.
function onClick(event: MouseEvent) {
  if (!dragged) return
  dragged = false
  event.preventDefault()
  event.stopPropagation()
}
</script>

<template>
  <section class="carousel" :class="{ over: nameOver, hover: nameOnHover }" aria-roledescription="carousel" :aria-label="label">
    <div ref="track" class="track" tabindex="0" role="group" :aria-label="`${label}: slides`"
      :data-dragging="dragging || undefined" @scroll.passive="onScroll" @wheel.passive="stop" @keydown="onKeydown" @dragstart.prevent @click.capture="onClick"
      @pointerdown="onPointerdown" @pointermove="onPointermove" @pointerup="onRelease" @pointercancel="onRelease" @pointerleave="!dragging && onRelease($event)">
      <div v-for="n in count" :key="n" class="slide" role="group" aria-roledescription="slide" :aria-label="`${n} of ${count}`" :inert="n - 1 !== current || undefined">
        <slot :index="n - 1">
          <button v-if="slides" class="picture" type="button" aria-haspopup="dialog" :aria-label="`Preview ${slides[n - 1].name}`" @click="preview = true">
            <img class="image fill" :src="slides[n - 1].src" alt=""><span class="name">{{ slides[n - 1].name }}</span>
          </button>
        </slot>
      </div>
    </div>
    <div class="row">
      <button class="icon-button back" type="button" aria-label="Previous slide" title="Previous" @click="move(-1)"><Icon name="chevron" /></button>
      <div class="dots">
        <button v-for="n in count" :key="n" type="button" :aria-label="`Slide ${n}`" :aria-current="n - 1 === current || undefined" @click="show(n - 1)" />
      </div>
      <button class="icon-button" type="button" aria-label="Next slide" title="Next" @click="move(1)"><Icon name="chevron" /></button>
    </div>
    <CarouselPreview v-if="slides" v-model:open="preview" :index="current" :slides="slides" @update:index="jump" @close="onPreviewClose" />
  </section>
</template>

<style scoped>
.carousel { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; }
.track { display: flex; overflow-x: auto; scroll-snap-type: x mandatory; border-radius: var(--radius); scrollbar-width: none; cursor: grab; }
.track[data-dragging] { cursor: grabbing; user-select: none; }
.track::-webkit-scrollbar { display: none; }
.slide { flex: 0 0 100%; min-width: 0; scroll-snap-align: start; scroll-snap-stop: always; }

.picture { position: relative; display: grid; gap: 8px; width: 100%; padding: 0; border: 0; text-align: start; cursor: zoom-in; }
.picture:is(:hover, :active):not(:disabled) { background: none; transform: none; }
.picture:focus-visible { outline-offset: -2px; }
.track[data-dragging] .picture { cursor: grabbing; }
.name { color: var(--muted); font-size: 12px; overflow-wrap: anywhere; transition: opacity .15s; }
.over .name { position: absolute; inset: auto 0 0; padding: 8px 12px; border-radius: 0 0 var(--radius) var(--radius); background: color-mix(in srgb, var(--panel) 85%, transparent); color: var(--text); font-size: 13px; font-weight: 600; }
@media (hover: hover) { .hover .picture:not(:hover, :focus-visible) .name { opacity: 0; } }

.row { justify-content: center; }
.back .icon { transform: rotate(180deg); }
.dots { display: flex; }
.dots button { display: grid; place-items: center; width: 24px; height: 32px; padding: 0; }
.dots button:is(:hover, :active):not(:disabled) { background: none; }
.dots button::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: var(--muted); opacity: .5; transition: opacity .15s, background .15s; }
.dots button:hover::before { opacity: 1; }
.dots button[aria-current]::before { background: var(--accent); opacity: 1; }
@media (max-width: 767px) { .dots button { width: 32px; height: 44px; } }
</style>
