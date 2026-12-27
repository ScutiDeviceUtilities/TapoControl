<script setup lang="ts">
import Icon from './Icon.vue'
import { dark, swapTheme, themeLabel } from './theme'

</script>

<template>
  <button class="icon-button" type="button" :aria-label="themeLabel" :title="themeLabel" @click="swapTheme"><Icon :name="dark ? 'sun' : 'moon'" /></button>
</template>
