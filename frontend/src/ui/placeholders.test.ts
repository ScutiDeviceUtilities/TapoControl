import { expect, test } from 'vitest'
import { trackPlaceholders } from './placeholders'

test('a field without a placeholder gets its label, also when it comes later', async () => {
  const stop = trackPlaceholders()
  document.body.innerHTML = `<label for="a">Name</label><input id="a"><label>City<textarea></textarea></label>
    <label for="m">Mail</label><input id="m" type="email"><input aria-label="Find" type="search">
    <label for="o">Own</label><input id="o" placeholder=" "><label for="r">Size</label><input id="r" type="range">`
  await new Promise((done) => setTimeout(done))
  stop()
  expect([...document.querySelectorAll('input, textarea')].map((field) => field.getAttribute('placeholder')))
    .toEqual(['Name', 'City', 'name@example.com', 'Find', ' ', null])
})
