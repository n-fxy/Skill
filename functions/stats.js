// Cloudflare Pages Function, GET /stats?k=<password>: how many times the APK was downloaded, by day and by country.
// Only for the site's owner: the password is the STATS_KEY secret of the Pages project; anyone else gets "not found".
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

async function counts(kv, prefix) {
  const keys = (await kv.list({ prefix })).keys.map((k) => k.name);
  return Promise.all(keys.map(async (k) => [k.slice(prefix.length), parseInt((await kv.get(k)) || '0', 10)]));
}

export async function onRequestGet({ request, env }) {
  const k = new URL(request.url).searchParams.get('k');
  // what is missing, in the owner's words (the counts themselves stay behind the password)
  const no = (msg, status) => new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<body dir="rtl" style="font:18px/1.7 system-ui,sans-serif;padding:16px">${msg}</body>`, { status, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' } });
  if (!env.STATE) return no('KV یا <b>STATE</b> نەهاتییە گرێدان: Settings ← Bindings بپشکنە، پاشی Deployments ← Retry deployment.', 503);
  if (!env.STATS_KEY) return no('<b>STATS_KEY</b> نینە: Settings ← Variables and Secrets بپشکنە، پاشی Retry deployment.', 503);
  if (k !== env.STATS_KEY) {
    const form = '<form method="get" style="display:flex;flex-direction:column;gap:12px;max-width:320px">' +
      '<label for="k">پەیڤا نهێنی</label><input id="k" name="k" type="password" autocomplete="current-password" required ' +
      'style="font:inherit;padding:10px 12px;border:1px solid #999;border-radius:10px">' +
      '<button style="font:inherit;padding:10px;border:0;border-radius:10px;background:#1f4796;color:#fff">ئامارێ ڤەکە</button></form>';
    return no((k ? '<p style="color:#b00020">پەیڤا نهێنی خەلەتە.</p>' : '') + form, k ? 403 : 200);
  }
  const all = parseInt((await env.STATE.get('all')) || '0', 10);
  const days = (await counts(env.STATE, 'd:')).slice(-30).reverse();
  const countries = (await counts(env.STATE, 'c:')).sort((a, b) => b[1] - a[1]);
  let name = (c) => c;
  try {
    const dn = new Intl.DisplayNames(['en'], { type: 'region' });
    name = (c) => {
      if (c === 'XX') return '?';
      try { return dn.of(c) || c; } catch (e) { return c; } // Cloudflare's own codes (T1 for Tor) are no region
    };
  } catch (e) { /* codes only */ }
  const rows = (list, f) => list.map(([a, n]) => `<tr><td>${esc(f(a))}</td><td>${n}</td></tr>`).join('');
  const html = `<!doctype html><html lang="ku" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>ئامارێن پاوانێ</title><style>
body{font:16px/1.6 system-ui,sans-serif;margin:0;padding:16px;background:#f6f3ec;color:#1c1c1e}
h1{font-size:20px;margin:0 0 4px}.big{font-size:40px;font-weight:700;color:#1f4796;margin:0 0 16px}
h2{font-size:16px;margin:20px 0 6px}table{border-collapse:collapse;width:100%;max-width:420px;background:#fff;border-radius:10px;overflow:hidden}
td{padding:8px 12px;border-bottom:1px solid #eee}td:last-child{text-align:left;font-weight:600}
@media (prefers-color-scheme:dark){body{background:#0b1226;color:#eee}table{background:#111b35}td{border-color:#22325a}.big{color:#d9b65f}}
</style></head><body>
<h1>هەمی دابەزاندنێن ئەپێ</h1><p class="big">${all}</p>
<h2>رۆژێن داوی (٣٠ رۆژ)</h2><table>${rows(days, (d) => d) || '<tr><td>هێشتا چ نینە</td></tr>'}</table>
<h2>وەڵات</h2><table>${rows(countries, name) || '<tr><td>هێشتا چ نینە</td></tr>'}</table>
</body></html>`;
  return new Response(html, { headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' } });
}
