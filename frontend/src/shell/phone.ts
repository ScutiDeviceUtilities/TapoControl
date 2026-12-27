import {shallowReactive} from "vue"

export const BAR_PAGES = 4
export const MORE = "/more"

export const phoneHead = shallowReactive<{title?: string; back?: string; actions?: HTMLElement}>({})
