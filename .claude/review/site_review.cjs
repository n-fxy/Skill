#!/usr/bin/env node
// Screenshots and checks of the Pawan website and web app at Android phone size, for the
// site-reviewer agent.
//
//   node .claude/review/site_review.cjs                 serves ./docs locally (default)
//   node .claude/review/site_review.cjs --url https://pawankurdi.pages.dev   the live site
//   node .claude/review/site_review.cjs --only app/#/prayer,app/#/surah/36    just these screens
//   -o DIR   output folder (default: review-site)
//
// Writes one PNG per screen (412 px wide, light theme, plus the home page in dark theme) and
// report.json: per screen, console errors, page errors, broken local files, failed external
// requests, horizontal overflow; plus missing book/video files and app/www sync.
const { chromium, devices } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const ROOT = path.resolve(__dirname, '../..');
const DOCS = path.join(ROOT, 'docs');
const OUT = path.resolve(opt('-o', 'review-site'));
const LIVE = opt('--url', null);
fs.mkdirSync(OUT, { recursive: true });

const SCREENS = [
  ['site_home', '', null],
  ['site_clips', '', '#clips'],
  ['site_books', '', '#books'],
  ['site_app', '', '#app'],
  ['site_about', '', '#about'],
  ['app_home', 'app/#/home', null],
  ['app_quran', 'app/#/quran', null],
  ['app_surah_1', 'app/#/surah/1', null],
  ['app_surah_2', 'app/#/surah/2', null],
  ['app_surah_112', 'app/#/surah/112', null],
  ['app_search', 'app/#/search?q=' + encodeURIComponent('رحمة'), null],
  ['app_prayer', 'app/#/prayer', null],
  ['app_qibla', 'app/#/qibla', null],
  ['app_more', 'app/#/more', null],
  ['app_adhan', 'app/adhan.html', null],
];

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.webp': 'image/webp', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf',
  '.webmanifest': 'application/manifest+json', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4',
  '.ogg': 'audio/ogg', '.mp4': 'video/mp4', '.pdf': 'application/pdf', '.apk': 'application/octet-stream' };

function serve() {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      let p = decodeURIComponent(req.url.split('?')[0]);
      if (p === '/yt') { res.writeHead(200, { 'Content-Type': 'application/json' }); return res.end('[]'); }
      let f = path.join(DOCS, p);
      if (!f.startsWith(DOCS)) { res.writeHead(403); return res.end(); }
      if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
      if (!fs.existsSync(f)) { res.writeHead(404); return res.end('not found'); }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(f).toLowerCase()] || 'application/octet-stream' });
      if (req.method === 'HEAD') return res.end();
      fs.createReadStream(f).pipe(res);
    }).listen(0, '127.0.0.1', () => resolve(srv));
  });
}

(async () => {
  let srv = null, base = LIVE;
  if (!base) { srv = await serve(); base = `http://127.0.0.1:${srv.address().port}/`; }
  if (!base.endsWith('/')) base += '/';
  const only = opt('--only', null);
  const screens = only
    ? only.split(',').map(s => [s.replace(/[^a-z0-9]+/gi, '_').replace(/^_|_$/g, '') || 'home', s, null])
    : SCREENS;

  const browser = await chromium.launch();
  const ctx = await browser.newContext({
    ...devices['Pixel 7'], deviceScaleFactor: 1, locale: 'ckb', serviceWorkers: 'block',
    geolocation: { latitude: 36.867, longitude: 42.988 }, permissions: ['geolocation'],
  });
  const report = { base, screens: [] };

  for (const [name, url, anchor] of screens) {
    const page = await ctx.newPage();
    const r = { name, url, console_errors: [], page_errors: [], broken_local: [], external_failed: [] };
    const host = new URL(base).host;
    page.on('console', m => { if (m.type() === 'error') r.console_errors.push(m.text().slice(0, 200)); });
    page.on('pageerror', e => r.page_errors.push(String(e).slice(0, 200)));
    page.on('response', res => {
      if (res.status() >= 400) (new URL(res.url()).host === host ? r.broken_local : r.external_failed)
        .push(`${res.status()} ${res.url()}`.slice(0, 200));
    });
    page.on('requestfailed', q => {
      const u = q.url(); (new URL(u).host === host ? r.broken_local : r.external_failed).push(`failed ${u}`.slice(0, 200));
    });
    try {
      await page.goto(base + url, { waitUntil: 'networkidle', timeout: 15000 });
    } catch (e) { r.load = 'slow or failed: ' + String(e).split('\n')[0]; }
    await page.waitForTimeout(1200);
    // the app opens on a splash screen: wait until it is gone
    await page.waitForFunction(() => !document.querySelector('#splash'), null, { timeout: 8000 })
      .catch(() => { r.splash = 'still on screen after 8 s'; });
    if (anchor) {
      await page.evaluate(a => { const el = document.querySelector(a); if (el) el.scrollIntoView(); }, anchor);
      await page.waitForTimeout(700);
    }
    r.overflow_px = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    r.title = await page.title();
    await page.screenshot({ path: path.join(OUT, name + '.png') });

    if (name === 'site_home') {
      // dark theme, and the files the content lists
      const btn = await page.$('#themeBtn');
      if (btn) { await btn.click(); await page.waitForTimeout(500);
        await page.screenshot({ path: path.join(OUT, 'site_home_dark.png') }); await btn.click(); }
      const files = await page.evaluate(() => [].concat(
        (window.BOOKS || []).flatMap(b => [b.file, b.cover]),
        (window.CLIPS || []).map(c => c.video)).filter(f => f && !/^https?:/.test(f)));
      report.missing_files = [];
      for (const f of files) {
        const ok = LIVE ? (await ctx.request.head(base + f).catch(() => null))?.ok()
                        : fs.existsSync(path.join(DOCS, f));
        if (!ok) report.missing_files.push(f);
      }
    }
    report.screens.push(r);
    await page.close();
  }
  await browser.close();
  if (srv) srv.close();

  // The web app must be the same as the Android screens (android/tools/build_web.py copies them).
  try {
    const d = execSync('diff -rq android/app/src/main/assets/www docs/app || true', { cwd: ROOT }).toString()
      .split('\n').filter(l => l && !l.startsWith('Only in docs/app'));
    report.app_www_out_of_sync = d.slice(0, 20);
  } catch (e) { report.app_www_out_of_sync = ['could not compare: ' + e.message]; }
  if (!LIVE) report.note = 'Local copy: /yt (latest YouTube videos) runs only on Cloudflare, so it answers [] here; check it with --url.';

  fs.writeFileSync(path.join(OUT, 'report.json'), JSON.stringify(report, null, 1));
  for (const s of report.screens)
    console.log(`${s.name.padEnd(16)} overflow ${String(s.overflow_px).padStart(3)}px  errors ${s.console_errors.length + s.page_errors.length}  broken ${s.broken_local.length}  external ${s.external_failed.length}${s.load ? '  ' + s.load : ''}`);
  console.log('missing files:', (report.missing_files || []).length, '| app/www out of sync:', report.app_www_out_of_sync.length);
  console.log('screenshots and report.json in', OUT);
})().catch(e => { console.error(e); process.exit(1); });
