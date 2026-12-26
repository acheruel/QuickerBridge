// Smoke test of the portable page in a real browser (v1.09): it starts, every
// tab and window opens, an edit and undo reach the engine, both languages, and
// nothing is written to the console as an error.
//
//   python build_portable.py --no-release
//   npm install --no-save playwright && npx playwright install chromium
//   node tests/browser/smoke.cjs
//
// QB_PYODIDE_DIR: folder of the Pyodide release, used instead of the CDN where
// the CDN cannot be reached.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

const ROOT = path.resolve(__dirname, '../..');
const PYODIDE = process.env.QB_PYODIDE_DIR;
const PAGE = fs.readdirSync(ROOT).find(name => /^QuickerBridge-v.*\.html$/.test(name));

async function serveLocalPyodide(context) {
  await context.route('https://cdn.jsdelivr.net/**', route => {
    const file = path.join(PYODIDE, path.basename(new URL(route.request().url()).pathname));
    const type = {'.js': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json'};
    return route.fulfill({
      path: file,
      contentType: type[path.extname(file)] || 'application/octet-stream',
      headers: {'access-control-allow-origin': '*'},
    });
  });
}

async function main() {
  assert.ok(PAGE, 'build the portable page first');
  const browser = await chromium.launch();
  const context = await browser.newContext({viewport: {width: 1500, height: 1000}, locale: 'fr-CA'});
  if (PYODIDE) await serveLocalPyodide(context);
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => m.type() === 'error' && errors.push(m.text()));
  const step = async (name, run) => {
    await run();
    assert.deepEqual(errors, [], name);
    console.log('ok', name);
  };
  // An analysis of the model on screen is finished.
  const settled = () => page.waitForFunction(
    () => jobId && result && !calcBusy && !calcPending && jobId === String(revision), null, {timeout: 60000});

  await step('start-up', async () => {
    await page.goto(pathToFileURL(path.join(ROOT, PAGE)).href);
    await page.waitForFunction(() => typeof jobId !== 'undefined' && jobId, null, {timeout: 180000});
  });
  await step('input tabs', async () => {
    for (const tab of await page.$$eval('[data-panel]', all => all.map(b => b.dataset.panel))) {
      await page.click(`[data-panel="${tab}"]`);
      assert.ok((await page.innerText('#input-content')).length > 40, tab);
    }
  });
  await step('result views', async () => {
    for (const view of await page.$$eval('[data-view]:not(.hidden)', all => all.map(b => b.dataset.view))) {
      await page.click(`[data-view="${view}"]`);
      assert.ok(await page.isVisible(`#${view}-view`), view);
    }
    await page.click('[data-view="diagrams"]');
  });
  await step('edit, then undo', async () => {
    const top = () => page.evaluate(() => Math.max(...result.max.M));
    const before = await top();
    await page.click('[data-panel="geometry"]');
    await page.fill('#span-0', '31');
    await page.keyboard.press('Enter');
    await settled();
    assert.notEqual(await top(), before);
    await page.keyboard.press('Control+z');
    await settled();
    assert.equal(await top(), before);
  });
  await step('resistance and evaluation windows', async () => {
    await page.click('[data-panel="resistance"]');
    await page.click('#res-note-open');
    await page.waitForSelector('#res-checks .rn-card');
    await page.click('[data-res-close]');
    await page.waitForFunction(() => evReady());
    await page.click('#ev-open');
    await page.waitForSelector('#ev-diagrams svg');
    const lowest = () => page.evaluate(() => evReady() && evReady().summary.M.F);
    const automatic = await lowest();
    assert.ok(automatic > 0);
    await page.click('[data-ev-mode="u_moment"][data-on="true"]');
    await page.fill('[data-path="resistance.u_moment"]', '0.5');
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => evReady() && evReady().rows.M.some(v => v && v.U === 0.5));
    assert.ok(await lowest() < automatic);
    await page.click('[data-ev-close]');
  });
  await step('truck load fraction and section designer windows', async () => {
    await page.click('[data-panel="loads"]');
    await page.evaluate(() => axleOpenWindow());
    assert.ok(await page.isVisible('#axle-dialog'));
    await page.click('[data-axle-close]');
    await page.click('[data-panel="sections"]');
    await page.click('[data-designer-open]');
    assert.ok(await page.evaluate(() => dsOpenNow()));
    await page.keyboard.press('Escape');
  });
  await step('every load case', async () => {
    for (const mode of await page.$$eval('[data-mode]', all => all.map(b => b.dataset.mode))) {
      await page.click(`[data-mode="${mode}"]`);
      await settled();
      assert.equal(await page.evaluate(() => result.kind === 'thermal'), mode === 'thermal');
    }
    await page.click('[data-mode="both"]');
    await settled();
  });
  await step('English', async () => {
    await page.click('#en');
    assert.equal(await page.getAttribute('html', 'lang'), 'en');
    assert.match(await page.innerText('.input-tabs'), /Resistance/);
  });
  await browser.close();
}

main().catch(e => {
  console.error(e);
  process.exit(1);
});
