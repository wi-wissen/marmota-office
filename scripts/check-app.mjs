// SPDX-License-Identifier: AGPL-3.0-only
// Starts the built app with a file of each kind, types into it, saves it and looks for the text in the file.
//   node scripts/check-app.mjs <marmota-office> [folder for pictures]    (needs a display and playwright-core)
import { execFileSync, spawn } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, rmSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire(join(process.cwd(), 'x.js'));
const { chromium } = (() => { try { return require('playwright-core'); } catch { return require('playwright'); } })();

const app = resolve(process.argv[2]), pictures = process.argv[3] && resolve(process.argv[3]);
const assets = join(dirname(app), 'resources/assets');
const blanks = { docx: 'desktop-home/blanks/en.docx', xlsx: 'templates/new.xlsx', pptx: 'templates/new.pptx' };
const wait = ms => new Promise(done => setTimeout(done, ms));
const until = async (what, seconds, test) => {
  for (const end = Date.now() + seconds * 1000; Date.now() < end; await wait(250)) { const value = await test().catch(() => null); if (value) return value; }
  throw Error(`Waited ${seconds} s for: ${what}`);
};
const word = 'Murmeltier';
const parts = { docx: 'word/document.xml', xlsx: 'xl/*.xml', pptx: 'ppt/slides/*.xml' };

async function check(kind, port) {
  // Not in /tmp: the app treats files from there as temporary.
  const home = mkdtempSync(join(homedir(), 'marmota-check-')), file = join(home, `check.${kind}`);
  copyFileSync(join(assets, blanks[kind]), file);
  const env = { ...process.env, HOME: home, XDG_CONFIG_HOME: join(home, '.config'), XDG_SESSION_TYPE: 'x11', LANG: 'en_US.UTF-8', LANGUAGE: 'en' };
  delete env.WAYLAND_DISPLAY;
  const child = spawn(app, ['--no-sandbox', '--disable-gpu', `--remote-debugging-port=${port}`, file], { env, stdio: 'ignore' });
  let browser;
  try {
    browser = await until('the app', 40, () => chromium.connectOverCDP(`http://127.0.0.1:${port}`));
    const frame = await until('the editor', 60, async () => {
      for (const page of browser.contexts().flatMap(context => context.pages())) for (const frame of page.frames()) {
        if (await frame.evaluate(() => !!window.Common?.UI?.Themes && document.body.classList.contains('eo-compact-editor') && !document.querySelector('.asc-loadmask, .loadmask')).catch(() => false)) return frame;
      }
    });
    await wait(2500);
    const themes = await frame.evaluate(() => Object.keys(Common.UI.Themes.map()).join());
    if (themes !== 'theme-system,theme-white,theme-night') throw Error(`Themes: ${themes}`);
    // Animations switched off in the system: the editor must still measure the new size right after a change.
    await frame.page().emulateMedia({ reducedMotion: 'reduce' });
    await wait(300);
    const stale = await frame.evaluate(() => {
      const box = document.querySelector('#editor-container') ?? document.querySelector('#editor_sdk'), before = box.style.width;
      box.style.width = '700px';
      const width = box.offsetWidth;
      box.style.width = before;
      return width !== 700 && width;
    });
    if (stale) throw Error(`With animations switched off, a change of the size comes late (${stale} instead of 700)`);
    const page = frame.page(), area = await frame.locator('#editor_sdk').boundingBox();
    const spot = { docx: [.5, .3], xlsx: [.3, .4], pptx: [.55, .35] }[kind];
    await page.mouse.click(area.x + area.width * spot[0], area.y + area.height * spot[1]);
    await wait(500);
    await page.keyboard.type(word, { delay: 40 });
    if (kind === 'xlsx') await page.keyboard.press('Enter');
    await wait(700);
    if (pictures) { mkdirSync(pictures, { recursive: true }); await page.screenshot({ path: join(pictures, `${kind}.png`) }).catch(() => {}); }
    const before = statSync(file).mtimeMs;
    await page.keyboard.press('Control+s');
    await until('the saved file', 40, async () => statSync(file).mtimeMs !== before);
    await wait(500);
    if (!execFileSync('unzip', ['-p', file, parts[kind]]).includes(word)) throw Error('The saved file does not have the text');
    console.log(`${kind}: opened, edited, saved`);
    return true;
  } catch (error) {
    console.log(`${kind}: ${error.message}`);
    if (pictures) { mkdirSync(pictures, { recursive: true }); for (const [i, page] of (browser?.contexts().flatMap(context => context.pages()) ?? []).entries()) await page.screenshot({ path: join(pictures, `${kind}-failed-${i}.png`), timeout: 5000 }).catch(() => {}); }
    return false;
  } finally {
    child.kill(); await wait(1500); child.kill('SIGKILL');
    rmSync(home, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 });
  }
}

let good = true, port = 9400 + Math.floor(Math.random() * 400);
for (const kind of Object.keys(parts)) good = await check(kind, port++) && good;
process.exit(good ? 0 : 1);
