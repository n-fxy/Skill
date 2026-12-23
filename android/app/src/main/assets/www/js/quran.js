/* Quran data: surah index, per-surah text, bookmarks, last read, search. */
(function () {
  'use strict';
  var P = window.Pawan;
  var Q = P.Q = { index: null, cache: {} };

  // Tafsira Sanahi is the one text under the ayahs ("none" hides it)
  Q.TRANS = {
    t4: { name: 'تەفسیرا ساناهی', by: 'مامۆستا تەحسین ئیبراهیم دۆسکی (بادینی)' }
  };
  Q.trKey = function () { return 't4'; };
  Q.tr = function (d) { return d.t4; };
  /** Tafsira Sanahi explains some ayahs together: the [first, last] ayah of the group holding ayah a. */
  Q.group = function (d, a) {
    var g = d.g4 || [];
    for (var i = 0; i < g.length; i++) if (a >= g[i][0] && a <= g[i][1]) return g[i];
    return [a, a];
  };
  /** The explanation shown for ayah a (for a group, the explanation of the whole group). */
  Q.trText = function (d, a) { return d.t4[Q.group(d, a)[0] - 1]; };
  // a few short, well-known ayahs for "ayah of the day"
  Q.DAILY = [[2, 152], [2, 186], [2, 286], [3, 8], [3, 139], [3, 173], [7, 56], [8, 46], [9, 51], [11, 88],
    [13, 28], [14, 7], [16, 97], [17, 24], [18, 10], [20, 114], [21, 87], [25, 63], [29, 69], [33, 41],
    [39, 53], [40, 60], [49, 13], [51, 56], [55, 13], [59, 22], [65, 3], [93, 5], [94, 5], [94, 6]];

  function getJSON(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error(url); return r.json(); });
  }
  Q.loadIndex = function () {
    if (Q.index) return Promise.resolve(Q.index);
    return getJSON('data/index.json').then(function (d) { Q.index = d; return d; });
  };
  Q.surah = function (n) {
    if (Q.cache[n]) return Promise.resolve(Q.cache[n]);
    return getJSON('data/q/' + n + '.json').then(function (d) { Q.cache[n] = d; return d; });
  };
  /** The mushaf's pages (tools/build_mushaf.py); Q.M.at[s][a] is the page ayah a of surah s is on. */
  Q.mushaf = function () {
    if (Q.M) return Promise.resolve(Q.M);
    var font = document.fonts && document.fonts.load ? document.fonts.load('20px Hafs').catch(function () {}) : null;
    return Promise.all([getJSON('data/mushaf.json'), font]).then(function (r) { // pages are measured in that font
      var d = r[0];
      d.at = {};
      d.pages.forEach(function (pg, i) {
        pg.forEach(function (l) {
          if (l.length) l.forEach(function (g) { var m = d.at[g[0]] = d.at[g[0]] || {}; if (!m[g[1]]) m[g[1]] = i + 1; });
        });
      });
      Q.M = d; return d;
    });
  };
  // letters that join the letter after them, and letters that join the one before only (Arabic joining types D, R)
  var JOIN_D = 'بتثجحخسشصضطظعغفقكلمنهيئى', JOIN_R = 'اأإآٱدذرزوؤة';
  var MARK = /[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06dc\u06df-\u06e4\u06e7\u06e8\u06ea-\u06ed]/;
  /** Where a tatweel can stretch a word of the mushaf (the index of the letter it goes before), the last place
      first: between two joined letters, after the first one's marks; never inside lam-alef or the name of Allah,
      which the font draws as one shape. */
  Q.stretchAt = function (w) {
    if (/ل[^\u0621-\u064a]*ل[^\u0621-\u064a]*ه/.test(w)) return [];
    var out = [], prev = '';
    for (var i = 0; i < w.length; i++) {
      var c = w[i];
      if (MARK.test(c)) continue;
      if (prev && JOIN_D.indexOf(prev) > -1 && (JOIN_D + JOIN_R).indexOf(c) > -1 && !(prev === 'ل' && 'اأإآٱ'.indexOf(c) > -1)) out.push(i);
      prev = c;
    }
    return out.reverse();
  };
  Q.pageOf = function (s, a) { return (Q.M.at[s] || {})[a] || (Q.M.at[s] || {})[1] || 1; };
  Q.info = function (n) { return Q.index.surahs[n - 1]; };
  // a name on its own: without the case ending it has after "سُورَةُ" (هُودٍ → هُود), as it is read alone; the hamza
  // then sits on the alif (سَبَإٍ → سَبَأ, النَّبَإِ → النَّبَأ)
  Q.name = function (n) { return Q.info(n).ar.replace(/\u0625[\u064b-\u0650]$/, '\u0623').replace(/[\u064b-\u0650]$/, ''); };
  // NFC first: آ is stored as ا + a madda mark, which would go with the vowels (آل عمران → ال عمران)
  Q.plainName = function (n) { return Q.name(n).normalize('NFC').replace(/[\u064b-\u0670\u06d6-\u06ed]/g, ''); };
  /** An ayah's text (or a surah's name) for the screen, as the mushaf has it:
      - the opening letters of a surah with a madda on two joined letters in a row ("الٓمٓ", "طسٓمٓ", "عٓسٓقٓ"): the
        Quran font sets the letters so close that the two maddas run into one line (lam and mim the most); a tatweel
        between them (two between lam and mim) draws the letters apart, still joined, each with its own madda;
      - a madda on the small alif of an alif maqsura ("وَعَلَىٰٓ", "إِلَىٰٓ"): the font puts it over the letter
        before, against its stem and fatha; as the small high madda (which tools/quran_font.py moved in the font) it
        sits on the small alif, apart from them;
      - the words of js/kashida.js (P.kashida, made by tools/quran_spacing.py for the whole Quran): a tatweel
        between two joined letters whose marks the font would run into each other ("بِمَـآ", "فَلَمَّـآ").
      A fatha with a small alif after it ("ٱلرَّحْمَٰنِ", "أُو۟لَٰٓئِكَ") stays as it is: tools/quran_font.py moves the
      small alif (and a madda on it) off the fatha in the font; letters that do not join get more room in the font
      (tools/quran_spacing.py). tools/quran_marks.py makes these same changes, to measure them. */
  var kashida = null;
  function stretched() {
    if (!kashida) {
      kashida = {};
      (P.kashida || '').split(' ').forEach(function (w) {
        if (w) kashida[w.replace(/\+/g, '')] = w.replace(/\+/g, '\u0640');
      });
    }
    return kashida;
  }
  Q.show = function (t) {
    var k = stretched();
    return t.replace(/\u0644\u0653\u0645\u0653/g, '\u0644\u0653\u0640\u0640\u0645\u0653')
      .replace(/([\u0644\u0633\u0639\u0637\u062d\u064a\u0647\u0643\u0645\u0642\u0646\u0635])\u0653(?=[\u0621-\u064a]\u0653)/g, '$1\u0653\u0640')
      .replace(/\u0649\u0670\u0653/g, '\u0649\u0670\u06e4')
      .split(' ').map(function (w) { return k[w] || w; }).join(' ');
  };
  /** Q.show as HTML: the place of sajdah (۩) in the mushaf's own sign (a mihrab; the Quran font has a flower). */
  Q.html = function (t) { return P.esc(Q.show(t)).replace(/\u06e9/g, '<span class="sajda-sign">\u06e9</span>'); };
  Q.typeName = function (t) { return t === 'm' ? 'مەککی' : 'مەدەنی'; };

  // ---------- last read & bookmarks ----------
  Q.lastRead = function () { return P.load('lastRead', null); };
  Q.setLastRead = function (s, a) { P.save('lastRead', { s: s, a: a, t: Date.now() }); };
  Q.bookmarks = function () { return P.load('bookmarks', []); };
  Q.isBookmarked = function (s, a) { return Q.bookmarks().some(function (b) { return b.s === s && b.a === a; }); };
  Q.toggleBookmark = function (s, a) {
    var list = Q.bookmarks(), i = -1;
    list.forEach(function (b, k) { if (b.s === s && b.a === a) i = k; });
    if (i > -1) list.splice(i, 1); else list.unshift({ s: s, a: a, t: Date.now() });
    P.save('bookmarks', list);
    return i === -1;
  };

  // ---------- ayah of the day ----------
  Q.daily = function (date) {
    var d = date || new Date();
    var day = Math.floor((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000));
    return Q.DAILY[day % Q.DAILY.length];
  };

  // ---------- full-text search ----------
  var all = null;
  Q.loadAll = function () {
    if (all) return Promise.resolve(all);
    var jobs = [];
    for (var n = 1; n <= 114; n++) jobs.push(Q.surah(n));
    return Promise.all(jobs).then(function (list) {
      all = list.map(function (d) {
        return {
          n: d.n,
          a: d.a.map(P.norm),
          t4: d.t4.map(P.norm)
        };
      });
      return all;
    });
  };
  Q.search = function (query, limit) {
    var words = P.norm(query).split(/\s+/).filter(Boolean);
    if (!words.length) return Promise.resolve({ total: 0, items: [] });
    var tr = Q.trKey();
    return Q.loadAll().then(function (data) {
      var items = [], total = 0;
      data.forEach(function (s) {
        for (var i = 0; i < s.a.length; i++) {
          var hay = s.a[i] + ' ' + s[tr][i];
          if (words.every(function (w) { return hay.indexOf(w) > -1; })) {
            total++;
            if (items.length < (limit || 150)) items.push({ s: s.n, a: i + 1 });
          }
        }
      });
      return { total: total, items: items };
    });
  };
})();
