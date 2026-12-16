// Render <episodeDir>/scene.html (or hook.html) with Chromium.
// Usage: node render.js <epDir> frames <outDir> <durationSec> [workers]
//        node render.js <epDir> stills <outDir> t1 t2 ...
//        node render.js <epDir> hook <outPng> [page.html]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const FPS = 24;

async function openPage(browser, file) {
  const ctx = await browser.newContext({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 1.5 });
  const page = await ctx.newPage();
  page.on('pageerror', e => { console.error('PAGE ERROR', e.message); process.exit(1); });
  await page.goto('file://' + file);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  return page;
}

(async () => {
  const [ep, mode, out, ...rest] = process.argv.slice(2);
  const scene = path.join(path.resolve(ep), 'scene.html');
  const browser = await chromium.launch();
  if (mode === 'stills') {
    fs.mkdirSync(out, { recursive: true });
    const page = await openPage(browser, scene);
    for (const t of rest.map(Number)) {
      await page.evaluate(t => render(t), t);
      await page.screenshot({ path: path.join(out, `t${t.toFixed(1)}.jpg`), type: 'jpeg', quality: 85 });
    }
    console.log('stills ->', out);
  } else if (mode === 'frames') {
    fs.mkdirSync(out, { recursive: true });
    const dur = Number(rest[0]), workers = Number(rest[1] || 3), total = Math.round(dur * FPS);
    await Promise.all([...Array(workers)].map(async (_, w) => {
      const page = await openPage(browser, scene);
      for (let i = w; i < total; i += workers) {
        await page.evaluate(t => render(t), i / FPS);
        await page.screenshot({ path: path.join(out, String(i).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 92 });
      }
    }));
    console.log('frames', total);
  } else if (mode === 'hook') {
    const ctx = await browser.newContext({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 1.5 });
    const page = await ctx.newPage();
    await page.goto('file://' + path.join(path.resolve(ep), rest[0] || 'hook.html'));
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(300);
    await page.screenshot({ path: out, omitBackground: true });
    console.log('hook ->', out);
  }
  await browser.close();
})();
