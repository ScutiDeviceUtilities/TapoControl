<script setup lang="ts" generic="T extends { id: string | number; name: string }">
import { nextTick, onBeforeUnmount, reactive, ref, useId } from 'vue'
import Icon from './Icon.vue'

/** A finger drags only the handle, so the page still scrolls. */
export interface DragList<I> { id: string; title?: string; items: I[] }
export interface DragMove { id: string | number; from: string; to: string; index: number }
const props = withDefaults(defineProps<{ label: string; across?: boolean; empty?: string }>(), { across: true, empty: 'Nothing here. Drop an item here.' })
const lists = defineModel<DragList<T>[]>({ required: true })
const emit = defineEmits<{ move: [move: DragMove] }>()

const DRAG_START = 4
const GAP = 8
const SCROLL_EDGE = 48
const uid = useId()
const root = ref<HTMLElement>()
const ghost = ref<HTMLElement>()
const said = ref('')
const dropped = ref<string | number>()
const held = ref<{ item: T; from: string; width: number }>()
const target = reactive({ list: '', index: 0, y: 0 })
const at = reactive({ x: 0, y: 0 })

let grab: { pointer: number; item: T; from: string; x: number; y: number; row: HTMLElement; dx: number; dy: number } | undefined
let frame = 0
let scroller: Element | null = null
let dragged = false
let glow: ReturnType<typeof setTimeout> | undefined

const sections = () => [...root.value!.querySelectorAll<HTMLElement>('[data-list]')]

function place(id: string | number, to: string, index: number) {
  const from = lists.value.find(({ items }) => items.some((item) => item.id === id))
  const list = lists.value.find((other) => other.id === to)
  if (!from || !list) return // new data can arrive during a drag
  const old = from.items.findIndex((item) => item.id === id)
  if (from.id === to && old === index) return
  const item = from.items[old]
  lists.value = lists.value.map((other) => {
    if (other.id !== from.id && other.id !== to) return other
    const items = other.items.filter((one) => one.id !== id)
    return { ...other, items: other.id === to ? items.toSpliced(index, 0, item) : items }
  })
  said.value = `${item.name}: place ${index + 1}${list.title ? ` in ${list.title}` : ''}.`
  dropped.value = id
  clearTimeout(glow)
  glow = setTimeout(() => { dropped.value = undefined }, 600)
  emit('move', { id, from: from.id, to, index })
}

function aim() {
  const open = sections().filter(({ dataset }) => props.across || dataset.list === held.value!.from)
  if (!open.length) return
  const away = (box: DOMRect) => Math.hypot(Math.max(box.left - at.x, 0, at.x - box.right), Math.max(box.top - at.y, 0, at.y - box.bottom))
  const section = open.reduce((best, next) => away(next.getBoundingClientRect()) < away(best.getBoundingClientRect()) ? next : best)
  const rows = [...section.querySelectorAll<HTMLElement>('[data-item]')].filter(({ dataset }) => dataset.item !== String(held.value!.item.id)).map((row) => row.getBoundingClientRect())
  const index = rows.filter(({ top, height }) => top + height / 2 < at.y).length
  const start = section.querySelector('ul')!.getBoundingClientRect().top
  const line = index < rows.length ? rows[index].top - GAP / 2 : rows.length ? rows[rows.length - 1].bottom + GAP / 2 : start
  Object.assign(target, { list: section.dataset.list, index, y: line - section.getBoundingClientRect().top })
}

function scrollAtEdge() {
  if (scroller) {
    const { top, bottom } = scroller.getBoundingClientRect()
    const by = at.y < top + SCROLL_EDGE ? at.y - top - SCROLL_EDGE : at.y > bottom - SCROLL_EDGE ? at.y - bottom + SCROLL_EDGE : 0
    if (by) {
      scroller.scrollTop += Math.max(-SCROLL_EDGE, Math.min(SCROLL_EDGE, by)) / 4
      aim()
    }
  }
  frame = requestAnimationFrame(scrollAtEdge)
}

function onPointerdown(event: PointerEvent, item: T, from: string) {
  dragged = false
  const pressed = event.target as Element
  const handle = pressed.closest('.handle')
  if (event.button !== 0 || held.value || (!handle && (event.pointerType === 'touch' || pressed.closest('a, button, input, textarea, select, label, [contenteditable]')))) return
  const row = event.currentTarget as HTMLElement
  const box = row.getBoundingClientRect()
  grab = { pointer: event.pointerId, item, from, x: event.clientX, y: event.clientY, row, dx: event.clientX - box.left, dy: event.clientY - box.top }
}
function start({ pointer, item, from, row }: NonNullable<typeof grab>) {
  dragged = true
  root.value!.setPointerCapture?.(pointer)
  held.value = { item, from, width: row.offsetWidth }
  scroller = row.parentElement
  while (scroller && !(scroller.scrollHeight > scroller.clientHeight && /auto|scroll/.test(getComputedStyle(scroller).overflowY))) scroller = scroller.parentElement
  addEventListener('keydown', onEscape, true)
  frame = requestAnimationFrame(scrollAtEdge)
  void nextTick(() => ghost.value?.showPopover?.())
}
function onPointermove(event: PointerEvent) {
  if (event.pointerId !== grab?.pointer) return
  if (!held.value) {
    if (event.buttons === 0) { grab = undefined; return }
    if (Math.hypot(event.clientX - grab.x, event.clientY - grab.y) < DRAG_START) return
    start(grab)
  }
  Object.assign(at, { x: event.clientX, y: event.clientY })
  aim()
}
function stop() {
  cancelAnimationFrame(frame)
  removeEventListener('keydown', onEscape, true)
  held.value = grab = undefined
  target.list = ''
}
function onPointerup(event: PointerEvent) {
  if (event.pointerId !== grab?.pointer) return
  const landing = held.value && { id: held.value.item.id, list: target.list, index: target.index }
  stop()
  if (landing) place(landing.id, landing.list, landing.index)
}
function onEscape(event: KeyboardEvent) {
  if (event.key !== 'Escape') return
  event.preventDefault()
  event.stopPropagation()
  stop()
}
// The end of a drag is not a press on what lies under the pointer.
function onClick(event: MouseEvent) {
  if (!dragged) return
  dragged = false
  if (!event.detail) return // Enter or Space
  event.preventDefault()
  event.stopPropagation()
}

async function onKeydown(event: KeyboardEvent, id: string | number, listAt: number, index: number) {
  const down = { ArrowUp: -1, ArrowDown: 1 }[event.key]
  const side = { ArrowLeft: -1, ArrowRight: 1 }[event.key]
  if (!down && !(side && props.across)) return
  event.preventDefault()
  const list = lists.value[listAt + (side ?? 0)]
  const next = down ? index + down : Math.min(index, list?.items.length ?? 0)
  if (!list || next < 0 || (down && next >= list.items.length)) return
  place(id, list.id, next)
  await nextTick()
  const section = sections().find(({ dataset }) => dataset.list === list.id)
  const row = [...section?.querySelectorAll<HTMLElement>('[data-item]') ?? []].find(({ dataset }) => dataset.item === String(id))
  row?.querySelector<HTMLElement>('.handle')?.focus()
}
onBeforeUnmount(() => { stop(); clearTimeout(glow) })
</script>

<template>
  <div ref="root" class="drag-lists" :class="{ dragging: held }" role="group" :aria-label="label" @pointermove="onPointermove" @pointerup="onPointerup" @pointercancel="stop" @lostpointercapture="held && stop()" @click.capture="onClick" @dragstart.prevent>
    <section v-for="(list, listAt) in lists" :key="list.id" class="box" :class="{ over: target.list === list.id }" :data-list="list.id" :aria-label="list.title || label">
      <h3 v-if="list.title" class="row spread">{{ list.title }}<span class="muted number">{{ list.items.length }}</span></h3>
      <TransitionGroup tag="ul" name="sort">
        <li v-for="(item, index) in list.items" :key="item.id" :class="{ held: held?.item.id === item.id, dropped: dropped === item.id }" :data-item="item.id" @pointerdown="onPointerdown($event, item, list.id)">
          <button class="icon-button handle" type="button" :aria-label="`Move ${item.name}`" :aria-describedby="`${uid}-how`" title="Drag, or use the arrow keys" @keydown="onKeydown($event, item.id, listAt, index)"><Icon name="grip" /></button>
          <div class="content"><slot :item="item">{{ item.name }}</slot></div>
        </li>
      </TransitionGroup>
      <p v-if="!list.items.length" class="hint empty">{{ empty }}</p>
      <span v-if="target.list === list.id" class="line" :style="{ top: `${target.y}px` }" />
    </section>
    <div v-if="held" ref="ghost" class="ghost" popover="manual" aria-hidden="true" inert :style="{ width: `${held.width}px`, transform: `translate(${at.x - grab!.dx}px, ${at.y - grab!.dy}px)` }">
      <span class="icon-button"><Icon name="grip" /></span><div class="content"><slot :item="held.item">{{ held.item.name }}</slot></div>
    </div>
    <span :id="`${uid}-how`" hidden>Up and down change the order.{{ across && lists.length > 1 ? ' Left and right move it to another list.' : '' }}</span>
    <span class="sr-only" role="status">{{ said }}</span>
  </div>
</template>

<style scoped>
.drag-lists { position: relative; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr)); gap: 16px; }
.dragging { cursor: grabbing; user-select: none; }
.box { position: relative; display: grid; grid-template-columns: minmax(0, 1fr); align-content: start; gap: 8px; min-width: 0; min-height: 96px; padding: 12px; border-radius: var(--radius); background: var(--panel); transition: border-color .12s, background-color .12s; }
.box.over { background: var(--accent-soft); }
ul { display: grid; gap: 8px; margin: 0; padding: 0; list-style: none; }
li, .ghost { display: flex; align-items: center; gap: 4px; min-height: 44px; padding: 4px 12px 4px 4px; border-radius: var(--radius); background: var(--surface); }
@media (hover: hover) { li { cursor: grab; } }
.drag-lists:not(.dragging) li:hover { background: var(--hover); }
.dragging li, .dragging .handle { cursor: grabbing; }
li.held { opacity: .35; }
li.dropped { animation: dropped .6s ease-out; }
@keyframes dropped { from { background: var(--accent-soft); } }
.content { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.handle { cursor: grab; touch-action: none; }
.ghost { position: fixed; inset: 0 auto auto 0; margin: 0; color: var(--text); overflow: visible; pointer-events: none; box-shadow: 0 8px 24px #0006; }
.line { position: absolute; inset-inline: 12px; height: 2px; margin-block-start: -1px; border-radius: 999px; background: var(--accent); pointer-events: none; }
.empty { padding: 4px; }
.sort-move { transition: transform .2s ease; }
.sort-leave-active { display: none; }
@media (max-width: 767px) { .handle { width: 44px; height: 44px; } }
</style>
