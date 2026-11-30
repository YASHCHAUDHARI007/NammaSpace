// Uses Playwright from the bundled workspace runtime. No application code is changed.
import { createRequire } from 'node:module';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const work = path.join(root, 'video-work/round2');
const runtime = process.env.NAMMA_PLAYWRIGHT_ROOT;
const require = createRequire(runtime ? path.join(runtime, 'package.json') : import.meta.url);
const { chromium } = require('playwright');
await fs.mkdir(work, { recursive: true });
const browser = await chromium.launch({ headless: true, channel: 'chrome' });
const start = Date.now();
const context = await browser.newContext({
  viewport: { width: 1280, height: 720 },
  recordVideo: { dir: path.join(work, 'recording'), size: { width: 1280, height: 720 } }
});
const page = await context.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
const segments = [];
const sleep = (ms) => page.waitForTimeout(ms);
async function segment(name, duration, actions) {
  const t = Date.now();
  console.log(`Recording ${name}`);
  await actions();
  await sleep(Math.max(1, duration * 1000 - (Date.now() - t)));
  segments.push({ name, start: (t - start) / 1000, duration: (Date.now() - t) / 1000 });
}
async function walk(key, ms) { await page.keyboard.down(key); await sleep(ms); await page.keyboard.up(key); }
async function look(dx, dy = 0) {
  await page.mouse.move(650, 320);
  await page.mouse.down();
  await page.mouse.move(650 + dx, 320 + dy, { steps: 60 });
  await page.mouse.up();
}
async function shot(name) { await page.screenshot({ path: path.join(work, `${name}.png`) }); }

try {
  await page.goto(process.env.NAMMA_RECORD_URL || 'http://localhost:3100', { waitUntil: 'networkidle', timeout: 120000 });
  await page.getByRole('button', { name: 'Start exploring', exact: true }).waitFor({ state: 'visible', timeout: 120000 });
  await page.getByRole('button', { name: 'Start exploring', exact: true }).click({ timeout: 120000 });
  await sleep(5000);
  await segment('floor-walk', 30, async () => {
    await shot('floor-walk');
    await sleep(3000); await walk('w', 2600); await sleep(3000);
    await look(70); await sleep(3000); await look(-120); await sleep(3000);
    await look(50); await walk('w', 2200); await sleep(2000);
  });
  await page.getByLabel('Scene', { exact: true }).selectOption('floor1-504');
  await sleep(18000);
  await segment('room-504', 25, async () => {
    await shot('room-504');
    await sleep(3000); await look(100); await sleep(2500); await look(-180); await sleep(2500); await look(80);
    await walk('w', 1300); await sleep(2000);
    await page.getByRole('button', { name: 'Show walkable area and obstacles', exact: true }).click();
    await sleep(2500); await shot('collision-proxies');
    await page.getByRole('button', { name: 'Show walkable area and obstacles', exact: true }).click();
  });
  await page.getByRole('button', { name: 'Floor map', exact: true }).first().click();
  await sleep(2000);
  await segment('search-and-route', 35, async () => {
    const input = page.getByRole('textbox', { name: 'Search destinations on this floor' });
    await input.fill('503'); await sleep(3000); await shot('search-503');
    await page.locator('#floor-nav-results').getByRole('option').filter({ hasText: 'Room 503' }).first().click();
    await sleep(7000); await shot('route-503');
    await page.getByRole('button', { name: 'Clear route', exact: true }).click();
    await input.fill('nearest stairs'); await sleep(4000); await shot('nearest-stairs');
    await page.locator('#floor-nav-results').getByRole('option').first().click(); await sleep(4000);
    await page.getByRole('button', { name: 'Clear route', exact: true }).click();
    await input.fill('503'); await sleep(1500);
    await page.locator('#floor-nav-results').getByRole('option').filter({ hasText: 'Room 503' }).first().click();
    await sleep(2500);
  });
  await page.getByRole('button', { name: 'Walk through the real 3D scan', exact: true }).click();
  await sleep(16000);
  await segment('room-503', 30, async () => {
    await shot('room-503');
    await sleep(3000); await look(100); await sleep(3000); await look(-180); await sleep(3000);
    await look(80); await walk('w', 1200); await sleep(4000);
    await page.getByRole('button', { name: 'Back to start position', exact: true }).click(); await sleep(3000);
  });
  const video = page.video();
  await context.close();
  const source = await video.path();
  await fs.writeFile(path.join(work, 'recording.json'), JSON.stringify({ source, segments, pageErrors: errors }, null, 2));
  console.log(JSON.stringify({ source, segments, pageErrors: errors }, null, 2));
} finally { await browser.close(); }
