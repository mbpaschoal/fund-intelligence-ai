// Browser audit of the text lab. Run with Playwright installed separately.
const { chromium, webkit } = require('playwright')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const url = process.argv[2] || 'http://127.0.0.1:8783/'
const capture = process.argv.includes('--capture')
const wrapper = process.argv.includes('--streamlit')
async function test(browser, width) {
  const ctx = await browser.newContext({viewport:{width,height:900},acceptDownloads:true})
  const p = await ctx.newPage()
  const outside=[], errors=[]
  p.setDefaultTimeout(9000)
  p.on('pageerror',e=>errors.push(e.message))
  p.on('request',r=>{
    if (/^https?:/.test(r.url()) && new URL(r.url()).origin !== new URL(url).origin) outside.push(r.url())
  })
  await p.goto(url)
  const doc = wrapper ? p.frameLocator('iframe').first() : p
  const el = s=>doc.locator(s)
  const check = async () => {
    assert(await el('html').evaluate(e=>e.scrollWidth<=e.clientWidth+1),'overflow')
  }
  const processDocs = async () => el('.lab-card button.primary').first().click()
  const download = async () => {
    const pending=p.waitForEvent('download')
    await el('.lab-decision button').click()
    const file=await pending
    return JSON.parse(fs.readFileSync(await file.path(),'utf8'))
  }
  await el('[data-view="lab"]').first().focus()
  await p.keyboard.press('Enter')
  await el('#lab-text').waitFor()
  await check()
  const start=await el('#lab-text').inputValue()
  await processDocs()
  await el('#lab-scope').waitFor()
  assert.equal(await el('#lab-scope option').count(),3)
  await check()
  for (const [index, currency, closing, outstanding] of [[0,'USD','112.00','50.00'],[1,'USD','151.00','0.00'],[2,'EUR','62.00','0.00']]) {
    await el('#lab-scope').selectOption(String(index))
    const result=await download()
    assert.equal(result.version,'6.0')
    assert.equal(result.rows.length,1)
    const row=result.rows[0]
    assert.deepEqual([row.currency,row.expected,row.outstanding],[currency,closing,outstanding])
    assert(row.sources.every(s=>s.text.includes('currency='+currency)&&s.line>0))
  }
  await el('.lab-actions button').nth(1).click()
  await processDocs()
  await el('#lab-note').fill('Verificar os dois IDs.')
  const duplicate=await download()
  assert.equal(duplicate.reviewer_note,'Verificar os dois IDs.')
  assert.equal(duplicate.rows[0].difference,'4.00')
  for(const code of ['possible_duplicate','manifest_missing','hypothesis_duplicate'])
    assert(duplicate.rows[0].alerts.some(a=>a.code===code))
  await check()
  if(capture && width!==320) await p.screenshot({path:'docs/lab-'+width+'.png',fullPage:true})
  const input=await el('#lab-text').inputValue()
  await el('#lab-text').fill(input.replace('amount=4.00','amount=-4.00'))
  assert(await el('.lab-results').isHidden())
  await processDocs()
  assert(await el('.lab-results').isHidden())
  await el('#language').click()
  await el('#lab-text').fill(input.split('\n').filter(l=>!l.includes('id=HZ-D2')).join('\n').replace('HZ-D1,HZ-D3','HZ-D1'))
  await processDocs()
  const revised=(await download()).rows[0]
  assert.equal(revised.difference,'0.00')
  assert.equal(revised.status,'match')
  await check()
  await el('.lab-actions button').last().click()
  assert.equal(await el('#lab-text').inputValue(),start)
  assert.deepEqual(errors,[])
  assert.deepEqual(outside,[])
  console.log(width,'OK · 5 JSON · partial, duplicate, correction, recovery')
  await ctx.close()
}
;(async()=>{
  const browser=await (process.argv.includes('--webkit') ? webkit : chromium).launch()
  try { for(const width of [1360,390,320]) await test(browser,width) }
  finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
