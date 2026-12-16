// Render scene.html to a JPEG frame sequence (1080x1920, 24 fps), or preview stills.
// Usage: node render.js frames <outDir> <durationSec> [workers]
//        node render.js stills <outDir> t1 t2 ...
//        node render.js hook <outPng>
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const FPS = 24;
const url = 'file://' + path.join(__dirname, 'scene.html');

async function openPage(browser, file = url, transparent = false) {
  const ctx = await browser.newContext({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 1.5 });
  const page = await ctx.newPage();
  await page.goto(file);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  return page;
}

(async () => {
  const [mode, out, ...rest] = process.argv.slice(2);
  const browser = await chromium.launch();
  if (mode === 'stills') {
    fs.mkdirSync(out, { recursive: true });
    const page = await openPage(browser);
    for (const t of rest.map(Number)) {
      await page.evaluate(t => render(t), t);
      await page.screenshot({ path: path.join(out, `t${t.toFixed(1)}.jpg`), type: 'jpeg', quality: 85 });
    }
  } else if (mode === 'frames') {
    fs.mkdirSync(out, { recursive: true });
    const dur = Number(rest[0]), workers = Number(rest[1] || 3);
    const total = Math.round(dur * FPS);
    await Promise.all([...Array(workers)].map(async (_, w) => {
      const page = await openPage(browser);
      for (let i = w; i < total; i += workers) {
        await page.evaluate(t => render(t), i / FPS);
        await page.screenshot({ path: path.join(out, String(i).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 92 });
      }
    }));
    console.log('frames', total);
  } else if (mode === 'hook') {
    const ctx = await browser.newContext({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 1.5 });
    const page = await ctx.newPage();
    await page.goto('file://' + path.join(__dirname, 'hook.html'));
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(300);
    await page.screenshot({ path: out, omitBackground: true });
  }
  await browser.close();
})();
