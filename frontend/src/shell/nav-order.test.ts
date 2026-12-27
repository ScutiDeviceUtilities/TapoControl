import {config, flushPromises, mount} from "@vue/test-utils"
import {beforeEach, expect, test} from "vitest"
import {h} from "vue"
import {createMemoryHistory, createRouter, RouterView} from "vue-router"
import {apiKey} from "../api/api"
import {demoApi} from "../api/demo"
import {APP, NAV} from "../app.config"
import {narrow} from "../ui/narrow"
import AppShell from "./AppShell.vue"
import PhoneHead from "./PhoneHead.vue"

config.global.provide = {[apiKey as symbol]: demoApi(0)}
const KEY = `${APP.key}.sidebar.order`

beforeEach(() => {
  localStorage.clear()
  // jsdom has neither.
  HTMLElement.prototype.setPointerCapture = () => {}
  HTMLElement.prototype.animate = (() => {}) as never
})

async function shell() {
  const router = createRouter({history: createMemoryHistory(), routes: [{path: "/:page", component: {template: "<i />"}}]})
  await router.push("/overview")
  const page = mount(AppShell, {attachTo: document.body, global: {plugins: [router]}})
  const labels = () => page.findAll(".shell-rail a[aria-keyshortcuts]").map((link) => link.text())
  return {page, router, labels}
}

const at = (clientY: number) => ({clientY, button: 0, isPrimary: true, pointerId: 1})

test("dragging a page moves it, keeps the order and does not open the page", async () => {
  const {page, router, labels} = await shell()
  const devices = page.findAll(".shell-rail a")[1]!
  await devices.trigger("pointerdown", at(50))
  await devices.trigger("pointermove", at(50 + 66))
  await devices.trigger("pointerup", at(50 + 66))
  await devices.trigger("click", {button: 0})
  await flushPromises()
  expect(labels()).toEqual(["Overview", "Energy", "Settings", "Devices", "MCP"])
  expect(router.currentRoute.value.path).toBe("/overview")
  expect(page.findAll(".shell-tabs a").map((link) => link.text())).toEqual(["Overview", "Energy", "Devices", "Settings", "More"])
  page.unmount()
  expect((await shell()).labels()[3]).toBe("Devices")
})

test("a press without a move opens the page, and Escape cancels a drag", async () => {
  const {page, router, labels} = await shell()
  const before = labels()
  const devices = page.findAll(".shell-rail a")[1]!
  await devices.trigger("pointerdown", at(50))
  await devices.trigger("pointermove", at(150))
  await devices.trigger("keydown", {key: "Escape"})
  await devices.trigger("pointerup", at(150))
  expect(labels()).toEqual(before)
  await new Promise((done) => setTimeout(done))
  await devices.trigger("pointerdown", at(50))
  await devices.trigger("pointerup", at(51))
  await devices.trigger("click", {button: 0})
  await flushPromises()
  expect(router.currentRoute.value.path).toBe("/devices")
})

test("Alt and arrow keys move a page; a saved order without a newer page still shows it", async () => {
  localStorage.setItem(KEY, "/settings,/gone,/overview,/settings")
  const {page, labels} = await shell()
  expect(labels()).toHaveLength(NAV.length)
  expect(labels()[0]).toBe("Settings")
  await page.findAll(".shell-rail a")[0]!.trigger("keydown", {key: "ArrowDown", altKey: true})
  expect(labels()[1]).toBe("Settings")
})

test("the theme button is the only one below the pages", async () => {
  const {page} = await shell()
  expect(page.findAll(".shell-rail button").map((button) => button.text())).toEqual(["Use dark mode"])
  await page.get(".shell-rail button").trigger("click")
  expect(page.get(".shell-rail button").text()).toBe("Use light mode")
  expect(page.find(".shell-head .icon-button").exists()).toBe(false)
})

test("on phones the bar has four pages and More, and a page from More leads back to it", async () => {
  const {page, router} = await shell()
  const current = () => page.get(".shell-tabs [aria-current=page]").text()
  expect(page.findAll(".shell-tabs a").map((link) => link.text())).toEqual(["Overview", "Energy", "Devices", "Settings", "More"])
  expect([current(), page.get(".shell-page").text(), page.find(".shell-back").exists()]).toEqual(["Overview", "Overview", false])
  await router.push("/settings")
  expect([current(), page.get(".shell-page").text(), page.find(".shell-back").exists()]).toEqual(["Settings", "Settings", false])
  await router.push("/mcp")
  expect([current(), page.get(".shell-page").text(), page.get(".shell-back").attributes("href")]).toEqual(["More", "MCP", "/more"])
})

test("More pressed on the More page returns to the page before it", async () => {
  const {page, router} = await shell()
  const pressMore = async () => { await page.findAll(".shell-tabs a")[4]!.trigger("click", {button: 0}); await flushPromises(); return router.currentRoute.value.fullPath }
  await router.push("/energy?plug=1")
  expect(await pressMore()).toBe("/more")
  expect(await pressMore()).toBe("/energy?plug=1")
  page.unmount()
})

test("on phones pages slide towards the side of their tab", async () => {
  const slides: string[] = []
  // The page that opens starts at the side it comes from.
  HTMLElement.prototype.animate = ((frames: Keyframe[]) => {
    if (Array.isArray(frames)) slides.push(String(frames[0]!.transform).includes("-") ? "back" : "next")
  }) as never
  narrow.value = true
  try {
    const component = {template: "<i />"}
    const router = createRouter({history: createMemoryHistory(), routes: [...NAV.map(({to}) => to), "/more", "/lost"].map((path) => ({path, component}))})
    await router.push("/overview")
    const page = mount(AppShell, {global: {plugins: [router]}})
    const to = async (path: string) => { slides.length = 0; await router.push(path); await flushPromises(); return slides[0] }
    const at = () => page.get<HTMLElement>(".shell-tabs").element.style.getPropertyValue("--tab")
    expect([await to("/devices"), at()]).toEqual(["next", "2"])
    expect([await to("/energy"), at()]).toEqual(["back", "1"])
    expect([await to("/more"), at()]).toEqual(["next", "4"])
    expect(await to("/lost")).toBeUndefined()
    page.unmount()
  } finally {
    narrow.value = false
  }
})

test("another page starts at its top, another view of the same page keeps its place", async () => {
  const component = {template: "<i />"}
  const router = createRouter({history: createMemoryHistory(), routes: [{path: "/energy/:view?", component}, {path: "/devices", component}]})
  await router.push("/energy")
  const page = mount(AppShell, {global: {plugins: [router]}})
  const view = page.get(".shell-view").element
  view.scrollTop = 300
  await router.push("/energy/day")
  await flushPromises()
  expect(view.scrollTop).toBe(300)
  await router.push("/devices")
  await flushPromises()
  expect(view.scrollTop).toBe(0)
})

test("a page puts its title, back arrow and buttons in the phone header, and takes them away again", async () => {
  const detail = {render: () => h(PhoneHead, {title: "Run 1", back: "/devices"}, () => h("button", "Refresh"))}
  const router = createRouter({history: createMemoryHistory(), routes: [{path: "/devices/1", component: detail}, {path: "/:page", component: {template: "<i />"}}]})
  await router.push("/devices/1")
  const page = mount(() => h(AppShell, null, () => h(RouterView)), {attachTo: document.body, global: {plugins: [router]}})
  await flushPromises()
  const head = page.get(".shell-mhead")
  expect(head.get(".shell-page").text()).toBe("Run 1")
  expect(head.get(".shell-back").attributes("href")).toBe("/devices")
  expect(head.get(".shell-actions").text()).toBe("Refresh")
  await router.push("/energy")
  await flushPromises()
  expect(head.text()).toBe("Energy")
  expect(head.find(".shell-back").exists()).toBe(false)
})
