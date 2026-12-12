const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { AxeBuilder } = require('@axe-core/playwright');

const base = process.env.SITE_URL || 'http://127.0.0.1:4000/awesome-grants/';
let browser;
before(async () => {
  browser = await chromium.launch({channel: process.env.CHROME_CHANNEL || undefined});
});
after(async () => { await browser?.close(); });

async function visit(t, path = '', width = 1280, fail = '') {
  const ctx = await browser.newContext({viewport: {width, height: 850}});
  const page = await ctx.newPage();
  const errors = [];
  page.setDefaultTimeout(6000);
  page.on('pageerror', error => errors.push(error.message));
  t.after(async () => {
    await ctx.close();
    assert.deepEqual(errors, []);
  });
  if (fail) await page.route(fail, route => route.abort());
  await page.goto(new URL(path, base).href);
  await page.waitForFunction(() => !document.querySelector('#total')?.textContent.startsWith('Loading'));
  return page;
}

test('search, multiple filters, shared URL, reset and pagination', async t => {
  const p = await visit(t);
  const size = () => p.locator('.listing').count();
  const first = await size();
  await p.locator('#more').click();
  assert.ok(await size() > first);
  await p.locator('#query').fill('zzmissingzz');
  assert.equal(await size(), 0);
  await p.locator('.empty button').click();
  await p.locator('#query').fill('Wellcome early');
  await p.locator('[value="Cash"]').check();
  await p.locator('[value="Postdocs / ECRs"]').check();
  await p.locator('[value="Students / PhD"]').check();
  assert.equal(await size(), 1);
  await p.reload();
  await p.waitForSelector('.listing');
  assert.match(await p.locator('.listing h3').textContent(), /Wellcome Early-Career/);
  assert.equal(await p.locator('input:checked').count(), 3);
  await p.locator('.reset').click();
  assert.equal(await size(), first);
  await p.selectOption('#sort', 'name');
  const names = await p.locator('.listing h3').allTextContents();
  assert.deepEqual(names, [...names].sort((a,b) => a.localeCompare(b)));
});

test('saved listings persist, open a source-backed dialog and can be removed', async t => {
  const p = await visit(t);
  const item = p.locator('.listing').first();
  const title = await item.locator('h3').textContent();
  await item.locator('.bookmark').click();
  await p.locator('#saved').click();
  await p.waitForSelector('.listing');
  assert.equal(await p.locator('.listing').count(), 1);
  assert.equal(await item.locator('h3').textContent(), title);
  await item.locator('h3 button').click();
  assert.equal(await p.locator('dialog').isVisible(), true);
  assert.match(await p.locator('dialog a').first().getAttribute('href'), /^https:\/\//);
  await p.keyboard.press('Escape');
  await item.locator('.bookmark').click();
  assert.match(await p.locator('.empty').textContent(), /empty/);
});

test('mobile filters, preset pages and keyboard menu navigation', async t => {
  const p = await visit(t, 'docs/audience/students/', 375);
  assert.equal(await p.locator('input[value="Students / PhD"]').isChecked(), true);
  assert.equal(await p.locator('#options').isVisible(), false);
  await p.locator('#filters > summary').click();
  await p.locator('input[value="Cash"]').check();
  await p.locator('#menu-toggle').click();
  await p.getByText('Browse', {exact:true}).click();
  await p.getByText('By region', {exact:true}).click();
  await p.getByText('Africa', {exact:true}).click();
  await p.waitForSelector('.listing');
  assert.equal(await p.locator('[value="Africa"]').isChecked(), true);
});

test('known closed rounds, undated feed items and duplicates', async t => {
  const p = await visit(t, '?q=Wellcome+Early-Career');
  assert.equal(await p.locator('.listing').count(), 1);
  await p.goto(base + '?source=Funding+feeds&support=Credits');
  await p.waitForSelector('.empty');
  await p.goto(base + '?past=1&sort=deadline');
  await p.waitForSelector('.listing');
  assert.equal(await p.locator('[name="past"]').isChecked(), true);
  assert.equal(await p.locator('#sort').inputValue(), 'deadline');
  assert.equal(await p.locator('.listing:first-child .meta').innerText().then(s => /20\d\d/.test(s)), true);
});

test('a failed feed leaves curated results usable', async t => {
  const p = await visit(t, '', 1000, '**/grants_live_master.json');
  assert.match(await p.locator('#notice').textContent(), /partial results/);
  assert.ok(await p.locator('.listing').count());
});

test('both datasets unavailable links to the static directory', async t => {
  const p = await visit(t, '', 1000, '**/data/*.json');
  await p.locator('#notice a').click();
  await p.waitForSelector('.prose');
  assert.ok(await p.locator('.prose h3').count() > 50);
});

test('phone reference tables show every field without horizontal scrolling', async t => {
  for (const path of ['docs/deadline-calendar/', 'docs/live-dashboard/', 'docs/quick-reference/']) {
    const p = await visit(t, path, 320);
    const cells = p.locator('tbody td');
    assert.ok(await cells.count() > 0, path);
    assert.ok(await cells.evaluateAll(items => items.every(cell => {
      const {left, right, height} = cell.getBoundingClientRect();
      return height > 0 && left >= 0 && right <= innerWidth && cell.scrollWidth <= cell.clientWidth;
    })), path);
  }
});

test('desktop and phone layouts fit and have no serious axe violations', async t => {
  for (const [path, width] of [['', 1440], ['', 320], ['docs/resources/', 375], ['docs/deadline-calendar/', 390]]) {
    const p = await visit(t, path, width);
    assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), path + width);
    const {violations} = await new AxeBuilder({page: p}).analyze();
    const serious = violations.filter(v => ['serious','critical'].includes(v.impact));
    assert.deepEqual(serious.map(v => [v.id, v.nodes[0].target, v.nodes[0].failureSummary]), []);
  }
});
