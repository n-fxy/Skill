// Cloudflare Pages Function: Clash Royale API for janaral.pages.dev
// The key lives only in the Cloudflare secret CR_API_KEY (never in this repo).
// Requests go through the RoyaleAPI proxy, so the key's allowed IP is 45.79.218.79.

const API = 'https://proxy.royaleapi.dev/v1';
const TAG_RE = /^[0289PYLQGRJCUV]{3,12}$/;
const TTL = { player: 90, clan: 300, cards: 86400, meta: 21600, clans: 600 };
const META_PLAYERS = 34; // keeps the whole meta build under 50 subrequests

const json = (body, status = 200, maxAge = 0) => new Response(JSON.stringify(body), {
  status,
  headers: {
    'content-type': 'application/json; charset=utf-8',
    'cache-control': maxAge ? `public, max-age=${maxAge}` : 'no-store',
  },
});

function cleanTag(raw) {
  let t = decodeURIComponent(raw || '').trim().toUpperCase().replace(/^#/, '').replace(/O/g, '0');
  return TAG_RE.test(t) ? t : null;
}

class ApiError extends Error {
  constructor(status, reason) { super(reason); this.status = status; this.reason = reason; }
}

async function cr(env, path) {
  const r = await fetch(API + path, {
    headers: { authorization: 'Bearer ' + env.CR_API_KEY, accept: 'application/json' },
  });
  const text = await r.text();
  let body = null;
  try { body = JSON.parse(text); } catch (e) { /* not json */ }
  if (!r.ok) throw new ApiError(r.status, (body && body.reason) || 'http_' + r.status);
  return body;
}

const enc = (t) => '%23' + t;

// ---------- slimming helpers (keep responses small for phones) ----------
const icon = (c) => (c.iconUrls && (c.iconUrls.medium || c.iconUrls.large)) || '';
const evoIcon = (c) => (c.iconUrls && c.iconUrls.evolutionMedium) || '';
const heroIcon = (c) => (c.iconUrls && c.iconUrls.heroMedium) || '';

function slimCard(c) {
  const o = { id: c.id, n: c.name, l: c.level, m: c.maxLevel, i: icon(c) };
  if (c.elixirCost != null) o.e = c.elixirCost;
  if (c.rarity) o.r = c.rarity;
  if (c.evolutionLevel) o.ev = c.evolutionLevel;
  if (c.maxEvolutionLevel) o.mev = c.maxEvolutionLevel;
  if (evoIcon(c)) o.ei = evoIcon(c);
  if (heroIcon(c)) o.hi = heroIcon(c);
  if (c.starLevel) o.s = c.starLevel;
  if (c.count != null) o.c = c.count;
  return o;
}

function slimSide(p) {
  return {
    tag: p.tag, name: p.name, crowns: p.crowns || 0,
    tc: p.trophyChange, st: p.startingTrophies,
    clan: p.clan ? { tag: p.clan.tag, name: p.clan.name } : null,
    cards: (p.cards || []).map(slimCard),
    hp: p.kingTowerHitPoints, elixirLeaked: p.elixirLeaked,
  };
}

function slimBattle(b) {
  return {
    type: b.type, time: b.battleTime,
    mode: b.gameMode && b.gameMode.name, arena: b.arena && b.arena.name,
    ladder: b.isLadderTournament, league: b.leagueNumber,
    team: (b.team || []).map(slimSide), opp: (b.opponent || []).map(slimSide),
  };
}

// ---------- handlers ----------
async function player(env, tag) {
  const [p, log, chests] = await Promise.allSettled([
    cr(env, `/players/${enc(tag)}`),
    cr(env, `/players/${enc(tag)}/battlelog`),
    cr(env, `/players/${enc(tag)}/upcomingchests`),
  ]);
  if (p.status === 'rejected') throw p.reason;
  const d = p.value;
  const out = {
    tag: d.tag, name: d.name, exp: d.expLevel, expPts: d.expPoints, starPts: d.starPoints,
    trophies: d.trophies, best: d.bestTrophies, wins: d.wins, losses: d.losses,
    battles: d.battleCount, three: d.threeCrownWins, chalMax: d.challengeMaxWins,
    chalCards: d.challengeCardsWon, tourCards: d.tournamentCardsWon, tourBattles: d.tournamentBattleCount,
    donations: d.donations, received: d.donationsReceived, totalDon: d.totalDonations,
    warWins: d.warDayWins, clanCards: d.clanCardsCollected, role: d.role,
    arena: d.arena && d.arena.name,
    clan: d.clan ? { tag: d.clan.tag, name: d.clan.name, badge: d.clan.badgeId } : null,
    pol: d.currentPathOfLegendSeasonResult || null,
    polLast: d.lastPathOfLegendSeasonResult || null,
    polBest: d.bestPathOfLegendSeasonResult || null,
    leagueStats: d.leagueStatistics || null,
    fav: d.currentFavouriteCard ? slimCard(d.currentFavouriteCard) : null,
    deck: (d.currentDeck || []).map(slimCard),
    support: (d.currentDeckSupportCards || []).map(slimCard),
    cards: (d.cards || []).map(slimCard),
    supportCards: (d.supportCards || []).map(slimCard),
    badges: (d.badges || []).map((b) => ({
      n: b.name, l: b.level, m: b.maxLevel, p: b.progress, t: b.target,
      i: b.iconUrls && b.iconUrls.large,
    })),
    achievements: (d.achievements || []).map((a) => ({ n: a.name, s: a.stars, v: a.value, t: a.target, info: a.info })),
    log: log.status === 'fulfilled' ? (log.value || []).slice(0, 30).map(slimBattle) : null,
    chests: chests.status === 'fulfilled' && chests.value && chests.value.items
      ? chests.value.items.map((c) => ({ i: c.index, n: c.name })) : null,
  };
  return out;
}

async function clan(env, tag) {
  const [c, river] = await Promise.allSettled([
    cr(env, `/clans/${enc(tag)}`),
    cr(env, `/clans/${enc(tag)}/currentriverrace`),
  ]);
  if (c.status === 'rejected') throw c.reason;
  const d = c.value;
  let rr = null;
  if (river.status === 'fulfilled' && river.value) {
    const v = river.value;
    rr = {
      state: v.state, period: v.periodType, day: v.periodIndex,
      clans: (v.clans || []).map((k) => ({
        tag: k.tag, name: k.name, fame: k.fame, repair: k.repairPoints, score: k.clanScore,
        done: k.finishTime && !/^1969|^1970/.test(k.finishTime),
      })).sort((a, b) => b.fame - a.fame),
      me: v.clan ? (v.clan.participants || []).map((p) => ({
        tag: p.tag, name: p.name, fame: p.fame, decks: p.decksUsed, today: p.decksUsedToday,
      })).sort((a, b) => b.fame - a.fame) : [],
    };
  }
  return {
    tag: d.tag, name: d.name, desc: d.description, type: d.type, badge: d.badgeId,
    score: d.clanScore, war: d.clanWarTrophies, req: d.requiredTrophies,
    donations: d.donationsPerWeek, count: d.members, loc: d.location && d.location.name,
    members: (d.memberList || []).map((m) => ({
      tag: m.tag, name: m.name, role: m.role, exp: m.expLevel, trophies: m.trophies,
      rank: m.clanRank, prev: m.previousClanRank, don: m.donations, rec: m.donationsReceived,
      seen: m.lastSeen, arena: m.arena && m.arena.name,
    })),
    river: rr,
  };
}

async function clanSearch(env, name) {
  const q = new URLSearchParams({ name, limit: '20' });
  const d = await cr(env, '/clans?' + q);
  return {
    items: (d.items || []).map((c) => ({
      tag: c.tag, name: c.name, score: c.clanScore, war: c.clanWarTrophies,
      count: c.members, req: c.requiredTrophies, loc: c.location && c.location.name, type: c.type,
    })),
  };
}

async function cards(env) {
  const d = await cr(env, '/cards');
  return {
    items: (d.items || []).map((c) => ({
      id: c.id, n: c.name, e: c.elixirCost, r: c.rarity, m: c.maxLevel,
      mev: c.maxEvolutionLevel || 0, i: icon(c), ei: evoIcon(c), hi: heroIcon(c),
    })),
    support: (d.supportItems || []).map((c) => ({ id: c.id, n: c.name, r: c.rarity, i: icon(c) })),
  };
}

async function topPlayers(env) {
  const tries = [
    ['pol', '/locations/global/pathoflegend/players?limit=' + META_PLAYERS],
    ['trophy', '/locations/global/rankings/players?limit=' + META_PLAYERS],
  ];
  for (const [src, path] of tries) {
    try {
      const j = await cr(env, path);
      if (j && j.items && j.items.length) return { src, items: j.items.slice(0, META_PLAYERS) };
    } catch (e) { /* try the next ranking */ }
  }
  return { src: null, items: [] };
}

async function meta(env) {
  const top = await topPlayers(env);
  const results = await Promise.allSettled(
    top.items.map((p) => cr(env, `/players/${enc(p.tag.replace('#', ''))}`)));
  const decks = new Map();
  const usage = new Map();
  const info = {};
  let counted = 0;
  results.forEach((r, i) => {
    if (r.status !== 'fulfilled') return;
    const d = r.value;
    const deck = d.currentDeck || [];
    if (deck.length !== 8) return;
    counted++;
    const rp = top.items[i];
    const who = { name: d.name, tag: d.tag, rank: rp.rank, elo: rp.eloRating || rp.trophies, clan: d.clan && d.clan.name };
    deck.forEach((c) => {
      usage.set(c.id, (usage.get(c.id) || 0) + 1);
      if (!info[c.id]) info[c.id] = { n: c.name, e: c.elixirCost, r: c.rarity, i: icon(c), ei: evoIcon(c), hi: heroIcon(c) };
    });
    const key = deck.map((c) => c.id).sort().join('.');
    if (!decks.has(key)) {
      decks.set(key, {
        cards: deck.map((c) => c.id),
        ev: deck.map((c) => c.evolutionLevel || 0), // per slot: 1 evolution, 2 hero
        players: [],
      });
    }
    decks.get(key).players.push(who);
  });
  const list = [...decks.values()].sort((a, b) =>
    b.players.length - a.players.length || a.players[0].rank - b.players[0].rank);
  return {
    src: top.src, at: new Date().toISOString(), players: counted,
    decks: list.slice(0, 24),
    usage: [...usage.entries()].sort((a, b) => b[1] - a[1]).slice(0, 24).map(([id, n]) => ({ id, n })),
    info,
  };
}

// ---------- cache wrapper ----------
async function cached(request, ctx, key, ttl, build) {
  const cache = typeof caches !== 'undefined' ? caches.default : null;
  const ck = new Request(new URL('/__crcache/' + key, request.url).toString());
  if (cache) {
    try { const hit = await cache.match(ck); if (hit) return hit; } catch (e) { /* no cache here */ }
  }
  const body = await build();
  const res = json(body, 200, Math.min(ttl, 600));
  if (cache) {
    const store = new Response(JSON.stringify(body), {
      headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': `public, max-age=${ttl}` },
    });
    try { ctx.waitUntil(cache.put(ck, store)); } catch (e) { /* ignore */ }
  }
  return res;
}

export async function onRequest(ctx) {
  const { request, env, params } = ctx;
  if (request.method !== 'GET') return json({ error: 'method' }, 405);
  const parts = [].concat(params.path || []);
  const what = parts[0] || '';
  if (!env.CR_API_KEY) return json({ error: 'no_key' }, 503);
  try {
    if (what === 'player' || what === 'clan') {
      const tag = cleanTag(parts[1]);
      if (!tag) return json({ error: 'bad_tag' }, 400);
      return await cached(request, ctx, what + '/' + tag, TTL[what], () =>
        what === 'player' ? player(env, tag) : clan(env, tag));
    }
    if (what === 'clans') {
      const name = (new URL(request.url).searchParams.get('name') || '').trim().slice(0, 40);
      if (name.length < 3) return json({ error: 'short' }, 400);
      return await cached(request, ctx, 'clans/' + encodeURIComponent(name.toLowerCase()), TTL.clans, () => clanSearch(env, name));
    }
    if (what === 'cards') return await cached(request, ctx, 'cards', TTL.cards, () => cards(env));
    if (what === 'meta') return await cached(request, ctx, 'meta/v2', TTL.meta, () => meta(env));
    return json({ error: 'not_found' }, 404);
  } catch (e) {
    if (e instanceof ApiError) {
      if (e.status === 404) return json({ error: 'not_found' }, 404);
      if (e.status === 403) return json({ error: 'key', reason: e.reason }, 502);
      if (e.status === 429) return json({ error: 'busy' }, 503);
      if (e.status === 503) return json({ error: 'maintenance' }, 503);
      return json({ error: 'upstream', status: e.status, reason: e.reason }, 502);
    }
    return json({ error: 'server', message: String(e && e.message || e) }, 500);
  }
}
