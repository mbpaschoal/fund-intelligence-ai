// DEMO-01 browser acceptance. Run with Playwright 1.62.1 installed separately:
// node qa-v8.cjs http://127.0.0.1:8788/v8/ [--webkit]
const assert = require('node:assert/strict')
const {readFile} = require('node:fs/promises')
const {performance} = require('node:perf_hooks')

function browserLibrary() {
  try {
    return require('playwright')
  } catch (error) {
    if (error.code !== 'MODULE_NOT_FOUND') throw error
    return require('playwright-core')
  }
}

// Oracle locked before exercising the candidate. Source: f861027,
// evaluation/pilot/{ops,value}.json. Bank and office EUR differ by design.
// USD 100 + 30 - 20 + 5 - 3 = 112; USD 112 + 50 - 12 + 1 = 151.
const expected = {
  bank: {paid: 80, eur: 62, q1: 112, q2: 151, pending: 0},
  office: {paid: 80, eur: 22, q1: 112, q2: 151, pending: 0},
  firstSettlement: {paid: 30, pending: 50},
  sourceIds: ['AU-C1', 'AU-P1', 'AU-P2'],
  bankNet: {base: 71000, noAdoption: -48700, free: 119700, lostTime: -168400},
}

async function start(browser, url, viewport, hasTouch = false) {
  const context = await browser.newContext({viewport, hasTouch, acceptDownloads: true, serviceWorkers: 'block'})
  const page = await context.newPage()
  page.setDefaultTimeout(5000)
  const requests = []
  const errors = []
  const webSockets = []
  const failedResponses = []
  const origin = new URL(url).origin
  await context.route('**/*', route => {
    const request = route.request()
    return new URL(request.url()).origin === origin && ['GET', 'HEAD'].includes(request.method())
      ? route.continue()
      : route.abort()
  })
  page.on('request', request => requests.push({
    origin: new URL(request.url()).origin,
    method: request.method(),
    type: request.resourceType(),
  }))
  page.on('response', response => {
    if (response.status() >= 400) failedResponses.push(response.status())
  })
  page.on('websocket', socket => webSockets.push(new URL(socket.url()).origin))
  page.on('pageerror', error => errors.push(error.message))
  const response = await page.goto(url, {waitUntil: 'load'})
  assert(response?.ok(), `Page status ${response?.status()}`)
  await page.locator('#start-bank').waitFor()
  assert.match(await page.locator('html').getAttribute('lang'), /^pt(?:-BR)?$/i)
  await page.waitForLoadState('networkidle')
  const loadRequests = requests.length
  await context.setOffline(true)

  return {
    context,
    page,
    verifyPrivacy() {
      assert(requests.every(request => request.origin === origin), 'Cross-origin request')
      assert(requests.every(request => ['GET', 'HEAD'].includes(request.method)), 'Request writes data')
      assert.deepEqual(requests.slice(loadRequests), [], 'Request after initial load')
      assert.deepEqual(webSockets, [], 'WebSocket attempted')
      assert.deepEqual(failedResponses, [], 'A page resource failed to load')
      assert.deepEqual(errors, [], 'Browser script errors')
      console.log(`${viewport.width}px: ${loadRequests} load requests, zero requests during offline journey`)
    },
  }
}

async function checkLayout(page) {
  const overflow = await page.locator('html').evaluate(root => root.scrollWidth - root.clientWidth)
  assert(overflow <= 1, `Horizontal overflow: ${overflow}px`)
}

async function checkContrast(page, selectors) {
  for (const selector of selectors) {
    const contrast = await page.locator(selector).evaluate(element => {
      const parse = string => string.match(/[\d.]+/g).map(Number)
      const lightness = rgb => rgb.slice(0, 3).reduce((total, value, index) => {
        const channel = value / 255
        const linear = channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4
        return total + linear * [0.2126, 0.7152, 0.0722][index]
      }, 0)
      const text = lightness(parse(getComputedStyle(element).color))
      for (let parent = element; parent; parent = parent.parentElement) {
        const background = parse(getComputedStyle(parent).backgroundColor)
        if (background.length === 3 || background[3] === 1) {
          const surface = lightness(background)
          return (Math.max(text, surface) + 0.05) / (Math.min(text, surface) + 0.05)
        }
      }
      throw new Error('Expected an opaque background for contrast measurement')
    })
    assert(contrast >= 4.5, `${selector}: text contrast ${contrast.toFixed(2)}:1`)
  }
}

async function keyboardActivate(page, id) {
  // Start before the first sequential focus stop on each keyboard journey segment.
  await page.locator(':focus').evaluateAll(elements => elements.forEach(element => element.blur()))
  const engine = page.context().browser().browserType().name()
  // WebKit on macOS uses Option+Tab to navigate the full set of controls.
  const tabKey = engine === 'webkit' && process.platform === 'darwin' ? 'Alt+Tab' : 'Tab'
  for (let index = 0; index < 45; index++) {
    await page.keyboard.press(tabKey)
    if (!(await page.locator(`#${id}:focus`).count())) continue
    const visible = await page.locator(`#${id}`).evaluate(element => {
      const style = getComputedStyle(element)
      return element.matches(':focus-visible') &&
        ((style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) >= 1) || style.boxShadow !== 'none')
    })
    assert(visible, `Keyboard focus is not visible on ${id}`)
    await page.keyboard.press('Enter')
    return
  }
  assert.fail(`Unreachable via Tab: ${id}`)
}

async function assertUnavailable(page, id) {
  const control = page.locator(`#${id}`)
  assert(!(await control.isVisible()) || await control.isDisabled(), `Unexpected action available: ${id}`)
}

async function download(page, decision) {
  await page.locator(`#${decision}`).click()
  const [file] = await Promise.all([
    page.waitForEvent('download'),
    page.locator('#export').click(),
  ])
  assert.match(file.suggestedFilename(), /\.json$/i)
  const result = JSON.parse(await readFile(await file.path(), 'utf8'))
  assert.equal(result.version, '8.0')
  assert.equal(result.synthetic, true)
  assert.equal(result.decision, decision)
  return result
}

function assertLedger(result, org, amounts = expected[org]) {
  assert.equal(result.org, org)
  for (const [field, amount] of Object.entries(amounts)) {
    assert.equal(result.ledger[field], amount, `${org} ${field}`)
  }
}

async function setRole(page, role) {
  await page.locator('#role').selectOption(role)
}

async function assertPageStatus(page, pattern) {
  await page.waitForFunction(({source, flags}) => {
    const statuses = document.querySelectorAll('[role=status], [role=alert], [aria-live]')
    const text = [...statuses].map(status => status.innerText).join(' ')
    return new RegExp(source, flags).test(text)
  }, {source: pattern.source, flags: pattern.flags}, {timeout: 1500})
}

async function bankJourney(page, otherPage) {
  const click = id => page.locator(`#${id}`).click()
  await checkLayout(page)
  await keyboardActivate(page, 'en')
  assert.match(await page.locator('html').getAttribute('lang'), /^en(?:-US)?$/i)
  assert.match(await page.locator('#intro h1').innerText(), /One call, two payments/i)
  await checkContrast(page, ['#en', '#start-bank', '#start-office'])
  await keyboardActivate(page, 'start-bank')
  assert.equal(await page.locator('#role').inputValue(), 'ops')
  await assertUnavailable(page, 'close')
  await keyboardActivate(page, 'process')
  assert.match(await page.locator('#paid').innerText(), /USD\s*30/)
  assert.match(await page.locator('#due').innerText(), /USD\s*50/)
  await assertUnavailable(otherPage, 'process')
  await click('interrupt')
  await assertUnavailable(page, 'send')
  await assertPageStatus(page, /interrupt|paused|pending|offline/i)
  await click('restore')
  assert.match(await page.locator('#paid').innerText(), /USD\s*30/)
  await page.locator('#missing').check()
  const send = page.locator('#send')
  if (await send.isVisible() && await send.isEnabled()) await send.click()
  await setRole(page, 'controller')
  await assertUnavailable(page, 'close')
  await checkContrast(page, ['#explain', '#review'])
  await click('costs')
  await assertUnavailable(page, 'expand')
  const incident = await download(page, 'stop')
  assertLedger(incident, 'bank', {...expected.firstSettlement, q1: 112, q2: 101, eur: 62})
  assert.equal(incident.sources.find(source => source.id === 'AU-P2').receipt, null)
  assert.deepEqual(incident.review, {treasury: false, controller: false})
  assert.equal(incident.economics.custom.net, expected.bankNet.base)

  await click('work')
  await setRole(page, 'ops')
  await click('recover-proof')
  if (await send.isVisible() && await send.isEnabled()) await send.click()
  await assertUnavailable(page, 'exclude')
  await click('inspect')
  const visible = await page.locator('body').innerText()
  for (const id of expected.sourceIds) assert.match(visible, new RegExp(id))
  assert.match(await page.locator('#balances').innerText(), /USD 181/)
  await click('exclude')
  await page.locator('#replay').press('Enter')
  assert.equal(await page.evaluate(() => document.activeElement.id), 'to-treasury')
  await click('replay')
  assert.match(await page.locator('#paid').innerText(), /USD\s*80/)
  await click('conflict')
  assert.match(await page.locator('#explain').innerText(), /USD 51/)
  await setRole(page, 'treasury')
  await assertUnavailable(page, 'attest')
  await setRole(page, 'ops')
  await click('resolve')
  await click('replay')
  await setRole(page, 'controller')
  await assertUnavailable(page, 'close')
  await setRole(page, 'treasury')
  await click('attest')
  await setRole(page, 'controller')
  await click('close')
  await click('costs')
  await checkLayout(page)
  const base = await download(page, 'expand')
  assertLedger(base, 'bank')
  assert.equal(base.economics.custom.net, expected.bankNet.base)
  assert.equal(base.economics.custom.cost, 48700)
  assert.equal(base.economics.custom.capacity, 239400)
  assert.equal(base.economics.custom.benefit, 119700)
  for (const id of expected.sourceIds) assert.match(JSON.stringify(base), new RegExp(id))
  assert.deepEqual(base.review, {treasury: true, controller: true})
  assert.equal(base.sources.find(source => source.id === 'COPY-P1').status, 'excluded')
  const exclusion = base.history.find(event => event.action === 'exclude-copy')
  assert.deepEqual([exclusion.before, exclusion.after], [181, 151])
  const replays = base.history.filter(event => event.action === 'replay')
  assert.equal(replays.length, 3)
  assert(replays.every(({added, paid}) => added === 0 && paid === 80))
  const conflict = base.history.find(event => event.action === 'rejected')
  assert.deepEqual([conflict.attempted, conflict.added], [51, 0])

  const input = (name, value) => page.locator(`#v-${name}`).fill(String(value))
  await input('adoption', 0)
  await assertUnavailable(page, 'expand')
  assert.equal((await download(page, 'correct')).economics.custom.net, expected.bankNet.noAdoption)
  await input('adoption', 70)
  await input('initial', 0)
  await input('monthly', 0)
  const free = (await download(page, 'correct')).economics.custom
  assert.equal(free.net, expected.bankNet.free)
  assert.equal(free.cost, 0)
  assert.equal(free.roi, null)
  await input('initial', 17500)
  await input('monthly', 2600)
  await input('minutes', -10)
  assert.equal((await download(page, 'correct')).economics.custom.net, expected.bankNet.lostTime)
  await input('minutes', 20)
  await input('volume', -1)
  await assertUnavailable(page, 'expand')
  await assertUnavailable(page, 'export')
  const volume = page.locator('#v-volume')
  assert.equal(await volume.getAttribute('aria-invalid'), 'true')
  const descriptions = await volume.getAttribute('aria-describedby')
  const error = page.locator(`#${descriptions.split(' ').at(-1)}`)
  assert.match(await error.innerText(), /invalid|limit|range|between|enter|number|minimum/i)
  await assertPageStatus(page, /marked fields/i)
  await click('home')
  await click('work')
  assert.equal(await page.locator('#role').inputValue(), 'controller', 'Work view reset on return')
  await click('reset')
  await assertUnavailable(page, 'export')
  await click('start-bank')
  assert.equal(await page.locator('#role').inputValue(), 'ops')
  await assertUnavailable(page, 'send')
}

async function officeJourney(page) {
  const click = id => page.locator(`#${id}`).click()
  await checkLayout(page)
  await click('start-office')
  await click('process')
  await checkLayout(page)
  await setRole(page, 'controller')
  await click('costs')
  await assertUnavailable(page, 'expand')
  assertLedger(await download(page, 'stop'), 'office', expected.firstSettlement)
  await click('work')
  await setRole(page, 'ops')
  await click('interrupt')
  await click('restore')
  await click('send')
  await page.locator('#missing').check()
  await setRole(page, 'controller')
  await assertUnavailable(page, 'close')
  await setRole(page, 'ops')
  await click('recover-proof')
  await click('inspect')
  await click('exclude')
  await page.locator('#replay').press('Enter')
  assert.equal(await page.evaluate(() => document.activeElement.id), 'to-treasury')
  await setRole(page, 'treasury')
  await click('attest')
  await setRole(page, 'controller')
  await click('close')
  await click('en')
  assert.match(await page.locator('html').getAttribute('lang'), /^en(?:-US)?$/i)
  await click('pt')
  assert.match(await page.locator('html').getAttribute('lang'), /^pt(?:-BR)?$/i)
  assert.match(await page.locator('#costs').innerText(), /Viabilidade/)
  await click('costs')
  await checkLayout(page)
  assertLedger(await download(page, 'correct'), 'office')
}

async function run() {
  const url = process.argv[2]
  assert(url, 'Usage: node qa-v8.cjs URL [--webkit]')
  const {chromium, webkit} = browserLibrary()
  const engine = process.argv.includes('--webkit') ? webkit : chromium
  const browser = await engine.launch()
  try {
    const desktop = await start(browser, url, {width: 1360, height: 900})
    const mobile = await start(browser, url, {width: 390, height: 844}, true)
    const started = performance.now()
    await bankJourney(desktop.page, mobile.page)
    console.log(`Institutional journey and counterexamples: ${Math.round(performance.now() - started)} ms automation`)
    await officeJourney(mobile.page)
    desktop.verifyPrivacy()
    mobile.verifyPrivacy()
    console.log(`${engine.name()}: bank and office journeys passed`)
  } finally {
    await browser.close()
  }
}

run().catch(error => {
  console.error(error)
  process.exitCode = 1
})
