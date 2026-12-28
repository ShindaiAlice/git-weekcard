// Optional browser regression check. Set NODE_PATH to playwright-core and install Edge.
const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const { chromium } = require('playwright-core')

async function run() {
  const browser = await chromium.launch({ channel: process.env.CHANNEL || 'msedge' })
  const root = path.resolve(__dirname, '..')
  const target = process.argv[2] || root
  const online = /^https?:/.test(target)
  const errors = []
  try {
    for (const zh of [false, true]) {
      const file = zh ? 'zh.html' : 'index.html'
      const url = online ? new URL(file, target).href : pathToFileURL(path.resolve(target, file)).href
      const page = await browser.newPage({ offline: !online, locale: 'zh-CN' })
      page.setDefaultTimeout(10000)
      page.on('pageerror', e => errors.push(e.message))
      await page.goto(url + '?view=calendar')
      assert(await page.isVisible('.calendar img'))
      assert.match(await page.getAttribute('nav a[lang]', 'href'), /view=calendar/)
      for (const width of [320, 375, 585, 600, 860, 881, 960, 1440]) {
        await page.setViewportSize({ width, height: 800 })
        const fits = await page.evaluate(() =>
          document.documentElement.scrollWidth <= innerWidth &&
          [...document.querySelectorAll('.tabs label,.calendar code')].every(el => el.scrollWidth <= el.clientWidth + 1))
        assert(fits, file + ' horizontal overflow at ' + width)
      }
      await page.click('label[for=share]')
      assert.doesNotMatch(await page.getAttribute('nav a[lang]', 'href'), /view=calendar/)
      await page.check('#compare')
      await page.click('label[for=calendar]')
      for (const theme of ['classic', 'storybook']) {
        await page.selectOption('#calendar-theme', theme)
        await page.locator('.calendar img').evaluate(img => img.decode())
        assert.equal(await page.inputValue('#theme'), theme)
        const command = await page.textContent('.calendar code')
        assert.match(command, /--calendar calendar\.svg$/)
        assert.doesNotMatch(command, /--compare/)
        assert.equal(command.includes('--theme storybook'), theme === 'storybook')
        const expected = 'calendar' + (theme === 'classic' ? '' : '-storybook') + (zh ? '.zh-CN.svg' : '.svg')
        const link = page.locator('.calendar .example')
        assert.equal(await link.getAttribute('download'), expected)
        // Browsers navigate local file links. The archive uses data URLs instead.
        if (online || (await link.getAttribute('href')).startsWith('data:')) {
          const [download] = await Promise.all([page.waitForEvent('download'), link.click()])
          assert.equal(download.suggestedFilename(), expected)
          assert.deepEqual(readFileSync(await download.path()), readFileSync(path.join(root, 'examples', expected)))
        }
      }
      await page.selectOption('.calendar .terminal select', 'local')
      assert.match(await page.textContent('.calendar code'), /git_weekcard\.py \. --last-week/)
      assert.match(await page.textContent('.share code'), /--compare$/)
      await page.click('.calendar .zoom')
      await page.click('#enlarge')
      assert.equal(await page.getAttribute('#enlarge', 'aria-pressed'), 'true')
      await page.keyboard.press('Escape')
      await page.locator('dialog').waitFor({state: 'hidden'})
      await page.click('nav a[lang]')
      assert(await page.isChecked('#calendar'))
      assert.equal(await page.getAttribute('html','lang'), zh ? 'en' : 'zh-CN')
      await page.close()
      console.log(file, 'calendar, 8 widths, commands, palettes, downloads and language link OK')
    }
    assert.deepEqual(errors, [])
  } finally {
    await browser.close()
  }
}
run().catch(error => { console.error(error); process.exitCode = 1 })
