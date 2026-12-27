<script setup lang="ts">
import { ref, useId, watch } from 'vue'
import { useApi } from '../api/api'
import { useData } from '../lib/data'
import { errorText } from '../lib/format'
import { press } from '../ui/usePress'

const api = useApi()
const { data: state, restart } = useData('state')
const id = useId()
const price = ref<number | ''>('')
const error = ref('')
const button = ref<HTMLButtonElement>()
let saved: number | '' = ''
// A new value never replaces what the user is typing.
watch(() => state.value?.price, (now) => {
  if (now === undefined || price.value !== saved) return
  price.value = saved = now || ''
}, { immediate: true })

async function save() {
  const next = price.value === '' ? 0 : price.value
  error.value = next >= 0 && next <= 1000 ? '' : 'Enter a price from 0 to 1000.'
  if (error.value) return
  const result = await press(button.value!, () => api.setPrice(next), { lazy: true, loading: 'Saving', done: 'Saved' })
  if (!result) return
  if (!result.ok) { error.value = errorText(result.error); return }
  saved = price.value
  await restart()
}
</script>

<template>
  <section class="panel">
    <h3>Electricity rate</h3>
    <form class="field" novalidate @submit.prevent="save">
      <label :for="id">Price per kWh</label>
      <div class="row rate">
        <input :id="id" v-model.number="price" type="number" min="0" max="1000" step="any" inputmode="decimal" placeholder="0.00" :aria-invalid="!!error" :aria-describedby="`${id}-hint ${id}-error`">
        <button ref="button" class="primary" type="submit" :data-widest="'Saving...\nFailed'">Save</button>
      </div>
      <p :id="`${id}-hint`" class="hint">Used for every cost in the app. Leave it empty to hide costs.</p>
      <p :id="`${id}-error`" class="field-error" role="alert">{{ error }}</p>
    </form>
  </section>
</template>

<style scoped>
.rate { flex-wrap: nowrap; }
.rate input { flex: 1; }
</style>
