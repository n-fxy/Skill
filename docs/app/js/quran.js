/* Quran data: surah index, per-surah text, bookmarks, last read, search. */
(function () {
  'use strict';
  var P = window.Pawan;
  var Q = P.Q = { index: null, cache: {} };

  Q.TRANS = {
    t3: { name: 'وەرگێڕانا بادینی', by: 'د. ئیسماعیل سگێری (بادینی)' },
    t1: { name: 'تەفسیرا ئاسان', by: 'بورهان محەمەد ئەمین (سۆرانی)' },
    t2: { name: 'وەرگێڕانا بامۆکی', by: 'محەمەد ساڵح بامۆکی (سۆرانی)' }
  };
  /** The translation shown under the ayahs ('t3' Badini when none or "off" is chosen). */
  Q.trKey = function () { var k = P.settings.trans; return Q.TRANS[k] ? k : 't3'; };
  Q.tr = function (d) { return d[Q.trKey()] || d.t1; };
  // Tafsira Sanahi (Mamosta Tahsin Ibrahim Doski) is not ours to copy; open it on TafsirKurd, where each ayah has a page
  var SANAHI = 'al-fatiha al-baqarah ali-imran an-nisa al-maidah al-anam al-araf al-anfal at-tawbah yunus hud yusuf ar-rad ibrahim al-hijr an-nahl al-isra al-kahf maryam taha al-anbiya al-hajj al-muminun an-nur al-furqan ash-shuara an-naml al-qasas al-ankabut ar-rum luqman as-sajdah al-ahzab saba fatir ya-sin as-saffat sad az-zumar ghafir fussilat ash-shura az-zukhruf ad-dukhan al-jathiyah al-ahqaf muhammad al-fath al-hujurat qaf adh-dhariyat at-tur an-najm al-qamar ar-rahman al-waqiah al-hadid al-mujadilah al-hashr al-mumtahanah as-saff al-jumuah al-munafiqun at-taghabun at-talaq at-tahrim al-mulk al-qalam al-haqqah al-maarij nuh al-jinn al-muzzammil al-muddaththir al-qiyamah al-insan al-mursalat an-naba an-naziat abasa at-takwir al-infitar al-mutaffifin al-inshiqaq al-buruj at-tariq al-ala al-ghashiyah al-fajr al-balad ash-shams al-layl ad-duha ash-sharh at-tin al-alaq al-qadr al-bayyinah az-zalzalah al-adiyat al-qariah at-takathur al-asr al-humazah al-fil quraysh al-maun al-kawthar al-kafirun an-nasr al-masad al-ikhlas al-falaq an-nas'.split(' ');
  Q.sanahi = function (n, a) { P.openExternal('https://tafsirkurd.com/quran/' + SANAHI[n - 1] + (a ? '/' + a : '')); };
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
  Q.info = function (n) { return Q.index.surahs[n - 1]; };
  Q.plainName = function (n) { return Q.info(n).ar.replace(/[ً-ٰٟ]/g, ''); };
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
          t1: d.t1.map(P.norm),
          t2: d.t2.map(P.norm),
          t3: (d.t3 || d.t1).map(P.norm)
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
