<script setup lang="ts">
import { computed } from 'vue'
import { NAV } from '../app.config'
import { BAR_PAGES } from '../shell/phone'
import { useNavOrder } from '../shell/useNavOrder'
import Icon from '../ui/Icon.vue'
import { dark, swapTheme, themeLabel } from '../ui/theme'

const { items } = useNavOrder(NAV)
const pages = computed(() => items.value.slice(BAR_PAGES))
</script>

<template>
  <div class="page">
    <h2 class="sr-only">More</h2>
    <nav v-if="pages.length" aria-label="More pages">
      <ul class="list-group">
        <li v-for="page in pages" :key="page.to">
          <RouterLink :to="page.to"><Icon :name="page.icon" /><span class="grow">{{ page.label }}</span><Icon name="chevron" /></RouterLink>
        </li>
      </ul>
    </nav>
    <ul class="list-group">
      <li><button type="button" @click="swapTheme"><Icon :name="dark ? 'sun' : 'moon'" /><span class="grow">{{ themeLabel }}</span></button></li>
    </ul>
  </div>
</template>

<style scoped>
.list-group { background: var(--surface); }
.list-group > li > :is(a, button) { min-height: 52px; padding-inline: var(--gutter); font-size: 15px; }
.icon { color: var(--muted); }
</style>
