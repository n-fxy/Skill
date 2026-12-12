// Cloudflare Pages Function, GET /yt: the newest uploads of the Pawan YouTube channel (its public feed, the latest
// 15), so a clip is on the website as soon as it is on YouTube. docs/clips.js has all of them from the last run of
// android/tools/build_clips.py; docs/assets/app.js puts the ones it has not got at the top.
// [{id, t: the title as on YouTube, d: date, s: 1 for a Short}]
const FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id=UCov_SAgk6dacgsyehprNcYA';
const NAMED = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };

function text(s) {
  return s.replace(/&(#x[0-9a-f]+|#\d+|\w+);/gi, (all, e) => {
    if (e[0] !== '#') return NAMED[e] || all;
    const n = e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
    return n > 0 && n < 0x110000 ? String.fromCodePoint(n) : all;
  });
}

export async function onRequestGet() {
  let list = [];
  try {
    const res = await fetch(FEED, { cf: { cacheTtl: 1800, cacheEverything: true } });
    if (res.ok) {
      const xml = await res.text();
      list = [...xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)].map((m) => {
        const e = m[1];
        const get = (re) => (re.exec(e) || [])[1] || '';
        return {
          id: get(/<yt:videoId>([\w-]{11})<\/yt:videoId>/),
          t: text(get(/<title>([\s\S]*?)<\/title>/)),
          d: get(/<published>(\d{4}-\d\d-\d\d)/),
          s: /\/shorts\//.test(get(/<link rel="alternate" href="([^"]+)"/)) ? 1 : 0,
        };
      }).filter((x) => x.id);
    }
  } catch (err) {
    // no feed just now: the site keeps the list it has
  }
  return new Response(JSON.stringify(list), {
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'public, max-age=900' },
  });
}
