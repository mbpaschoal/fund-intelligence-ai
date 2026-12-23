// Run with Playwright installed separately. No account or real documents.
const {chromium, webkit} = require('playwright')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const report = require('./web/report.json')
const url = process.argv[2] || 'http://127.0.0.1:8773/'
const local = process.argv.includes('--streamlit')
const capture = process.argv.includes('--capture')
const engine = process.argv.includes('--webkit') ? webkit : chromium


async function run(browser, width) {
  const viewport = {width, height: width < 600 ? 860 : 920}
  const context = await browser.newContext({viewport, acceptDownloads:true})
  const page = await context.newPage()
  page.setDefaultTimeout(8000)
  const requests = [], errors = []
  page.on('request', request => requests.push(request.url()))
  page.on('pageerror', error => errors.push(error.message))
  await page.goto(url)
  const doc = local ? page.frameLocator('iframe').first() : page
  const el = s => doc.locator(s)
  const check = async () => {
    const overflow = await el('html').evaluate(e => e.scrollWidth - e.clientWidth)
    assert(overflow <= 1, 'horizontal overflow ' + overflow)
    assert(await el('img').evaluateAll(images => images.every(i => i.naturalWidth > 0)))
  }
  await el('#language').waitFor()
  await page.waitForLoadState('networkidle')
  await check()
  if (!local) assert(!requests.some(r=>r.endsWith('/report.json')))
  if (capture && width !== 320) await page.screenshot({path: 'docs/home-'+width+'.png', fullPage:true})
  await el('[data-example="review"]').focus()
  await page.keyboard.press('Enter')
  await el('#download').waitFor()
  await check()
  assert.match(await el('#amounts').innerText(), /115,00/)
  assert.match(await el('#amounts').innerText(), /110,00/)
  if (!await el('#sources details').first().evaluate(d=>d.open)) await el('#sources summary').first().click()
  await el('#sources summary').nth(2).click()
  assert.match(await el('#sources').innerText(), /status=pending/)
  assert.match(await el('#sources').innerText(), /ST-AUR-Q1-USD/)
  if (capture && width !== 320) await page.screenshot({path:'docs/review-'+width+'.png', fullPage:true})
  const pending = page.waitForEvent('download')
  await el('#download').click()
  const file = await pending
  const result = JSON.parse(fs.readFileSync(await file.path(),'utf8'))
  assert.equal(result.version,report.version)
  assert.equal(result.synthetic,true)
  assert.deepEqual(result.rows,[report.rows[0]])
  assert(!JSON.stringify(result).includes('ST-VER'))
  await el('#language').click()
  assert.match(await el('#amounts').innerText(), /115\.00/)
  await el('#reset').click()
  await el('#currency').selectOption({label:'EUR'})
  assert.match(await el('#rows').innerText(),/EUR/)
  assert.doesNotMatch(await el('#rows').innerText(),/USD/)
  await el('nav [data-view="home"]').click()
  await el('nav [data-view="work"]').click()
  assert.match(await el('#rows').innerText(),/EUR/)
  await el('nav [data-view="home"]').click()
  await el('[data-example="match"]').click()
  assert.match(await el('#amounts').innerText(), /132\.00/)
  await check()
  await el('#reset').click()
  await el('#fund').selectOption({label:'Veredas'})
  assert.doesNotMatch(await el('#rows').innerText(),/Aurora/)
  await el('#reset').click()
  await el('#period').selectOption({label:'2026-Q1'})
  assert.doesNotMatch(await el('#rows').innerText(),/Q2/)
  if (!local) {
    await page.route('**/report.json*', route => route.fulfill({status:503,body:''}), {times:1})
    await page.reload()
    await el('nav [data-view="work"]').click()
    await el('#retry').click()
    await el('#download').waitFor()
  }
  assert.deepEqual(errors,[])
  const outside = requests.filter(r=>/^https?:/.test(r) && new URL(r).origin !== new URL(url).origin)
  assert.deepEqual(outside,[])
  console.log(width, 'OK', requests.length, 'requests, zero cross-origin HTTP')
  await context.close()
}

;(async()=>{
  const browser = await engine.launch()
  try {
    for (const width of [1360,390,320]) await run(browser,width)
  } finally {await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1})
