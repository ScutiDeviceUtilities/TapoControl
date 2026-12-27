<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { errorText } from '../lib/format'
import Icon from './Icon.vue'
import { PICTURE_TYPES, squarePicture } from './picture'
import UserAvatar from './UserAvatar.vue'

defineProps<{ name: string }>()
const picture = defineModel<string>({ required: true })
const input = ref<HTMLInputElement>()
const trigger = ref<HTMLButtonElement>()
const reading = ref(false)
const error = ref('')

async function pick() {
  const file = input.value!.files?.[0]
  if (!file) return
  reading.value = true
  error.value = ''
  try {
    picture.value = await squarePicture(file)
  } catch (caught) {
    error.value = errorText(caught)
  } finally {
    reading.value = false
    input.value!.value = '' // the same file can be chosen again
  }
}
async function remove() {
  picture.value = error.value = ''
  await nextTick()
  trigger.value?.focus()
}
</script>

<template>
  <div class="avatar-field" role="group" aria-label="Picture">
    <UserAvatar :name="name" :src="picture" size="large" />
    <div class="side">
      <div class="row">
        <input ref="input" type="file" hidden :accept="PICTURE_TYPES" @change="pick">
        <button ref="trigger" class="secondary" type="button" :aria-disabled="reading || undefined" @click="reading || input!.click()">
          <span v-if="reading" class="spinner" /><Icon v-else name="attach" />{{ picture ? 'Change' : 'Choose picture' }}
        </button>
        <button v-if="picture" class="icon-button" type="button" aria-label="Remove picture" title="Remove picture" @click="remove"><Icon name="trash" /></button>
      </div>
      <p class="field-error" role="alert">{{ error }}</p>
    </div>
  </div>
</template>

<style scoped>
.avatar-field { display: flex; align-items: center; gap: 16px; }
.side { flex: 1; min-width: 0; }
.secondary { display: inline-flex; align-items: center; gap: 8px; }
.spinner { width: 17px; height: 17px; flex: none; }
.side::before { content: ""; display: block; height: 18px; }
</style>
