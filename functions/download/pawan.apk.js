// Cloudflare Pages Function, GET /download/pawan.apk: serves the APK as before and counts the download, for the
// owner's page /stats. Needs a KV namespace bound as STATE in the Pages project; without it it only serves the file.
// Nothing about the person is kept: a total, a count per day and a count per country.
export async function onRequestGet({ request, env, waitUntil }) {
  const res = await env.ASSETS.fetch(request);
  const out = new Response(res.body, res);
  // _headers does not reach a Function's answer
  out.headers.set('Content-Type', 'application/vnd.android.package-archive');
  out.headers.set('Content-Disposition', 'attachment; filename="pawan.apk"');
  out.headers.set('Cache-Control', 'no-cache');
  out.headers.set('X-Pawan-Count', env.STATE ? 'on' : 'off'); // to check from outside that downloads are counted
  const range = request.headers.get('Range');
  // a download that is resumed or fetched in parts counts once, by its first part
  if (env.STATE && res.ok && (!range || /^bytes=0-/.test(range))) waitUntil(count(env.STATE, request));
  return out;
}

async function count(kv, request) {
  const day = new Date().toISOString().slice(0, 10);
  const country = (request.cf && request.cf.country) || 'XX';
  // shortcut: KV read-then-write can lose a count when two downloads land at the same moment; move to D1 if downloads get busy
  for (const key of ['all', 'd:' + day, 'c:' + country]) {
    const n = parseInt((await kv.get(key)) || '0', 10);
    await kv.put(key, String(n + 1));
  }
}
