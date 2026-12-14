/* Saving recitations on the phone, to listen without internet: a reciter's surahs, or the audio tafsir's clips
   (Mamosta Tahsin, "taf": all the clips of a surah at once).
   Android app: DownloadService keeps the files and ReciteService plays them. Web app: the browser's Cache Storage
   ("pawan-rec", "pawan-taf"), and sw.js answers the player from it. The screen is #/downloads. */
(function () {
  'use strict';
  var P = window.Pawan, Q = P.Q, $ = P.$, $$ = P.$$, esc = P.esc, icon = P.icon, kn = P.kn;
  var N = window.PawanNative, native = !!(P.hasNative() && N && N.dlStart);
  var CACHE = 'pawan-rec', TCACHE = 'pawan-taf';
  // reciters taken out of the list, whose saved surahs are deleted: Muhammad al-Muhaisni (5.4 to 5.6, by mistake for Rayan)
  var RETIRED = [{ id: 'muhaisni', base: 'https://cdn.mp3quran.net/audio/muhammad-muhaisni/r1/' }];
  var SITE = 'https://pawankurdi.pages.dev/app/';
  var webOk = !native && 'caches' in window && 'serviceWorker' in navigator && window.isSecureContext;

  function pad(s) { return ('00' + s).slice(-3); }
  function fileUrl(r, s) { return P.recBase(r) + P.recFile(r, s); }
  /** The audio tafsir, listed with the reciters on the downloads screen. */
  function tafR() { return { id: 'taf', name: 'تەفسیرا دەنگی – ' + P.tafAudio.by(), taf: true }; }
  function who(rid) { return rid === 'taf' ? tafR() : P.reciter(rid); }
  function abs(path) { return new URL(path, location.href).href; }
  /** What a web download of one surah fetches, and the cache that keeps it. */
  function urlsOf(r, s) { return r.taf ? P.tafAudio.clips(s).map(abs) : [fileUrl(r, s)]; }
  function cacheOf(r) { return r.taf ? TCACHE : CACHE; }
  function names() { return Q.index.surahs.map(function (x) { return Q.plainName(x.n); }); }

  // saved surahs per reciter, in memory so the player knows at once (on iPhone only a tap may start the sound)
  var SAVED = {};
  function mark(rid, s, on) { var m = SAVED[rid] = SAVED[rid] || {}; if (on) m[s] = true; else delete m[s]; }

  // ---------- web: Cache Storage ----------
  var ws = { running: false, rid: '', surah: 0, done: 0, total: 0, got: 0, size: 0, error: '' };
  var wq = [], wgen = 0, wctrl = null;

  /** A surah whose clips were cut again has a higher "v" in data/tafsir.json: drop the clips saved before (once). */
  function dropOldTafsir() {
    return P.tafAudio.load().then(function (t) {
      var seen = P.load('tafRev', {}), old = [];
      Object.keys(t.s || {}).forEach(function (n) { if ((t.s[n].v || 1) > (seen[n] || 1)) old.push(+n); });
      if (!old.length) return;
      return caches.open(TCACHE).then(function (c) {
        return c.keys().then(function (keys) {
          return Promise.all(keys.filter(function (q) {
            var m = /\/tafsir\/(\d{3})\//.exec(q.url); return m && old.indexOf(+m[1]) >= 0;
          }).map(function (q) { return c.delete(q); }));
        });
      }).then(function () {
        old.forEach(function (n) { seen[n] = t.s[n].v; });
        P.save('tafRev', seen);
      });
    }).catch(function () {});
  }
  function webRefresh() {
    return dropOldTafsir().then(dropRetired).then(function () { return webSaved(); });
  }
  function dropRetired() {
    return caches.open(CACHE).then(function (c) {
      return c.keys().then(function (keys) {
        return Promise.all(keys.filter(function (q) {
          return RETIRED.some(function (r) { return q.url.indexOf(r.base) === 0; });
        }).map(function (q) { return c.delete(q); }));
      });
    }).catch(function () {});
  }
  function webSaved() {
    return Promise.all([CACHE, TCACHE].map(function (n) {
      return caches.open(n).then(function (c) { return c.keys(); });
    })).then(function (v) {
      SAVED = {};
      v[0].forEach(function (q) {
        P.RECITERS.forEach(function (r) {
          var pre = P.recBase(r);
          if (q.url.indexOf(pre) === 0) mark(r.id, parseInt(q.url.slice(pre.length), 10), true);
        });
      });
      // a surah of the audio tafsir is saved once its "ok" is there (after all its clips)
      v[1].forEach(function (q) { var m = /\/tafsir\/(\d{3})\/ok$/.exec(q.url); if (m) mark('taf', +m[1], true); });
    }).catch(function () {});
  }
  function webStart(r, list) {
    if (ws.running && ws.rid !== r.id) webCancel();
    if (!ws.running) { ws.done = 0; ws.total = 0; }
    list.forEach(function (s) {
      if (P.dl.isSaved(r.id, s) || wq.indexOf(s) >= 0 || (ws.running && ws.surah === s)) return;
      wq.push(s); ws.total++;
    });
    ws.rid = r.id; ws.error = '';
    if (!ws.running && wq.length) {
      ws.running = true;
      try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) {}
      webNext(r, ++wgen);
    }
  }
  function webStop(err) { wgen++; wq = []; ws.running = false; ws.error = err || ''; if (wctrl) wctrl.abort(); }
  function webCancel() { webStop(''); }
  function webNext(r, my) {
    if (my !== wgen) return;
    var s = wq.shift();
    if (!s) { ws.running = false; return; }
    var urls = urlsOf(r, s), i = 0, tries = 0;
    ws.surah = s; ws.got = 0; ws.size = r.taf ? P.tafAudio.sizes()[s - 1] : 0;
    var base = 0; // bytes of the clips already saved
    (function attempt() {
      if (i >= urls.length) {
        // all there: the tafsir's surah is marked as saved
        var done = r.taf ? caches.open(TCACHE).then(function (c) { return c.put(abs('tafsir/' + pad(s) + '/ok'), new Response('1')); })
          : Promise.resolve();
        done.then(function () {
          mark(r.id, s, true);
          if (my !== wgen) return;
          ws.done++;
          webNext(r, my);
        }, fail);
        return;
      }
      var url = urls[i];
      ws.got = base;
      if (!r.taf) ws.size = 0;
      wctrl = 'AbortController' in window ? new AbortController() : null;
      caches.open(cacheOf(r)).then(function (c) {
        return c.match(url).then(function (hit) {
          if (hit) return hit.blob().then(function (b) { base += b.size; });   // saved before
          return fetch(url, { mode: 'cors', cache: 'no-store', signal: wctrl && wctrl.signal }).then(function (res) {
            if (!res.ok) throw new Error('http ' + res.status);
            var len = +res.headers.get('Content-Length') || 0, body = res, got = 0;
            if (!r.taf) ws.size = len;
            if (res.body && window.TransformStream) {
              body = new Response(res.body.pipeThrough(new TransformStream({
                transform: function (chunk, ct) { got += chunk.length; ws.got = base + got; ct.enqueue(chunk); }
              })), { headers: { 'Content-Type': r.taf ? 'audio/mp4' : 'audio/mpeg' } });
            }
            return c.put(url, body).then(function () {
              if (len && got && got !== len) { c.delete(url); throw new Error('short'); }
              base += len || got;
            });
          });
        });
      }).then(function () {
        if (my !== wgen) return;
        i++; tries = 0;
        attempt();
      }).catch(fail);
      function fail(e) {
        if (my !== wgen) return;
        if (e && (e.name === 'QuotaExceededError' || /quota/i.test(e.message || ''))) { webStop('space'); return; }
        if (++tries < 4) setTimeout(function () { if (my === wgen) attempt(); }, 3000 * tries);
        else webStop('net');
      }
    })();
  }
  function webRemove(rid, s) {
    var r = who(rid);
    return caches.open(cacheOf(r)).then(function (c) {
      if (s && !r.taf) return c.delete(fileUrl(r, s)).then(function () { mark(rid, s, false); });
      var pre = r.taf ? abs('tafsir/' + (s ? pad(s) + '/' : '')) : P.recBase(r);
      return c.keys().then(function (reqs) {
        return Promise.all(reqs.filter(function (q) { return q.url.indexOf(pre) === 0; })
          .map(function (q) { return c.delete(q); }));
      }).then(function () { if (s) mark(rid, s, false); else SAVED[rid] = {}; });
    }).then(function () { return true; }, function () { return false; });
  }

  // ---------- web: saving what is heard, quietly (one surah at a time, next to the downloads above) ----------
  var kq = [], kbusy = false;
  function keepNext() {
    var job = kq.shift();
    if (!job) { kbusy = false; return; }
    kbusy = true;
    var r = job.r, s = job.s, urls = urlsOf(r, s);
    if (P.dl.isSaved(r.id, s) || (ws.running && ws.rid === r.id)) { keepNext(); return; }
    caches.open(cacheOf(r)).then(function (c) {
      return urls.reduce(function (p, url) {
        return p.then(function () {
          return c.match(url).then(function (hit) {
            if (hit) return;
            return fetch(url, { mode: 'cors', cache: 'no-store' }).then(function (res) {
              if (!res.ok) throw new Error('http ' + res.status);
              return c.put(url, res);   // streamed into the cache; a cut connection keeps nothing
            });
          });
        });
      }, Promise.resolve()).then(function () {
        return r.taf ? c.put(abs('tafsir/' + pad(s) + '/ok'), new Response('1')) : null;
      });
    }).then(function () { mark(r.id, s, true); }, function () { /* the next time it is heard */ })
      .then(keepNext);
  }

  // ---------- the same calls for both ----------
  P.dl = {
    supported: native || webOk,
    isSaved: function (rid, s) { return !!(SAVED[rid] && SAVED[rid][s]); },
    count: function (rid) { return SAVED[rid] ? Object.keys(SAVED[rid]).length : 0; },
    /** Reads again what is saved (all reciters, or one). */
    refresh: function (rid) {
      if (native) {
        if (!rid) RETIRED.forEach(function (r) { try { N.dlDelete(r.id, 0); } catch (e) {} });
        (rid ? [who(rid)] : P.RECITERS.concat([tafR()])).forEach(function (r) {
          var list = []; try { list = JSON.parse(N.dlSaved(r.id)); } catch (e) {}
          SAVED[r.id] = {}; list.forEach(function (s) { mark(r.id, s, true); });
        });
        return Promise.resolve();
      }
      return webOk ? webRefresh() : Promise.resolve();
    },
    start: function (rid, list) {
      var r = who(rid);
      if (native) {
        return Q.loadIndex().then(function () {
          N.dlStart(JSON.stringify({ rid: r.id, base: r.taf ? SITE + 'tafsir/' : P.recBase(r),
            files: r.taf ? null : P.recFiles(r), name: r.name, surahs: list,
            // with the audio tafsir on, its clips for the same surahs come after them
            tafBase: !r.taf && P.settings.recTaf !== false ? SITE + 'tafsir/' : null }));
        });
      }
      if (webOk) webStart(r, list);
      return Promise.resolve();
    },
    cancel: function () { if (native) N.dlCancel(); else webCancel(); },
    /** Saves a surah being heard (the Android app does it in ReciteService). */
    keep: function (rid, s) {
      if (!webOk || P.dl.isSaved(rid, s)) return;
      var r = who(rid);
      if (kq.some(function (j) { return j.r.id === r.id && j.s === s; })) return;
      kq.push({ r: r, s: s });
      if (!kbusy) keepNext();
    },
    state: function () {
      if (native) { try { return JSON.parse(N.dlState()); } catch (e) { return {}; } }
      return ws;
    },
    remove: function (rid, s) {
      if (native) { var ok = N.dlDelete(rid, s || 0); P.dl.refresh(rid); return Promise.resolve(ok); }
      return webRemove(rid, s);
    }
  };
  if (P.dl.supported) P.dl.refresh();

  // ---------- the screen ----------
  function size(b) {
    if (!b || b < 0) return '';
    var t = b >= 1e9 ? (b / 1e9).toFixed(1) + ' GB' : Math.max(1, Math.round(b / 1e6)) + ' MB';
    return kn(t.replace('.', '٫'));
  }
  var ERR = {
    net: 'ئینتەرنێت برا. دیسان دەست پێ بکە، ژ وێرێ بەردەوام دبیت.',
    space: 'جهێ ڤالا ل سەر مۆبایلێ نەما. هندەک سوورەتان ژێببە، یان جهی ڤالا بکە.',
    time: 'دابەزاندن دەمەکێ درێژ بوو و راوەستا. دیسان دەست پێ بکە، ژ وێرێ بەردەوام دبیت.'
  };

  P.views.downloads = function (el) {
    // what is saved here: a reciter's surahs, or the audio tafsir's ("#/downloads?taf")
    var mode = /taf/.test(location.hash) ? 'taf' : 'rec';
    var r = mode === 'taf' ? tafR() : P.reciter(), sizes = null, timer = null, paintedTop = '', paintedList = '', lastDone = -1;
    var asked = {}, askedAt = 0; // what was asked here, shown as waiting until it is saved
    el.innerHTML = '<header class="bar"><button class="icon-btn" data-back aria-label="پاش">' + icon('back') + '</button>' +
      '<h1>دابەزاندنا قورئانێ</h1></header>' +
      '<div class="wrap">' +
        '<div class="seg dl-mode" id="dMode"><button type="button" data-m="rec">دەنگێ قارئی</button>' +
          '<button type="button" data-m="taf">تەفسیرا دەنگی</button></div>' +
        '<p class="note small dl-intro" id="dIntro"></p>' +
        '<div class="card dl-top">' +
          '<button class="act reciter-pick" id="dRec" type="button">' + icon('listen') + '<span class="spacer"></span>' + icon('chev') + '</button>' +
          '<div class="dl-sum" id="dSum"></div>' +
          '<div class="dl-prog" id="dProg" hidden><div class="dl-bar"><i></i></div><small></small></div>' +
          '<div class="dl-btns" id="dBtns"></div>' +
          '<p class="note small dl-err" id="dErr" hidden></p>' +
        '</div>' +
        '<div class="list dl-list" id="dList"><div class="empty">…</div></div>' +
        '<p class="note small" id="dNote"></p>' +
      '</div>';
    $$('[data-back]', el).forEach(function (b) { b.addEventListener('click', function () { P.goBack(); }); });

    if (!P.dl.supported) {
      $('.dl-top', el).innerHTML = '<p>ل ڤێ وێبگەرێ دابەزاندن نابیت. ئەپێ پاوان ل سەر ئەندرۆیدێ، یان سافاری ل سەر ئایفۆنێ بکار بینە.</p>';
      $('#dList', el).innerHTML = '';
      return null;
    }

    function load() {
      var want = r = mode === 'taf' ? tafR() : P.reciter();
      sizes = null; paintedTop = paintedList = '';
      $$('[data-m]', el).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.m === mode); });
      $('#dRec', el).hidden = mode === 'taf';
      $('#dRec .spacer', el).textContent = r.name;
      $('#dIntro', el).textContent = mode === 'taf' ?
        'تەفسیرا دەنگی یا ' + P.tafAudio.by() + ' ل سەر مۆبایلا خۆ دابەزینە. سوورەتێ ب دەنگێ قارئی ژی دابەزینە، پاشان هەردوو بێ ئینتەرنێت پێکڤە دهێن.' :
        'سوورەتان ل سەر مۆبایلا خۆ دابەزینە، پاشان بێ ئینتەرنێت گوهداری بکە.' +
          (native && P.settings.recTaf !== false ? ' تەفسیرا دەنگی یا وان سوورەتان ژی دگەل دهێتە دابەزاندن.' : '');
      var sz = mode === 'taf' ? P.tafAudio.load().then(function () { return P.tafAudio.sizes(); }) : P.recSizes(r.id);
      Promise.all([sz, Q.loadIndex(), P.dl.refresh()]).then(function (v) {
        if (r !== want) return;
        sizes = v[0] || []; paint();
      });
    }
    function missing(from, to) {
      var out = [];
      // (a surah without the audio tafsir, or that the reciter has not, has nothing to save)
      for (var s = from; s <= to; s++) if (!P.dl.isSaved(r.id, s) && sizes[s - 1]) out.push(s);
      return out;
    }
    function sum(list) { return list.reduce(function (a, s) { return a + (sizes[s - 1] || 0); }, 0); }

    function paint() {
      if (!sizes || !Q.index) return;
      var st = P.dl.state(), mine = st.running && st.rid === r.id, have = P.dl.count(r.id);
      var fresh = Date.now() - askedAt < 3000; // the service takes a moment to start
      if (!st.running && !fresh) asked = {};
      if (st.done !== lastDone) { lastDone = st.done; if (mine || !st.running) { P.dl.refresh(r.id); if (native && !r.taf) P.dl.refresh('taf'); } }
      var savedBytes = 0;
      for (var s = 1; s <= 114; s++) if (P.dl.isSaved(r.id, s)) savedBytes += sizes[s - 1] || 0;
      var all = missing(1, 114), amma = missing(78, 114);
      var pct = 0;
      if (mine) pct = Math.min(100, Math.floor((st.done + (st.size > 0 ? st.got / st.size : 0)) * 100 / Math.max(1, st.total)));

      var top = [have, savedBytes, mine, st.running && !mine ? st.rid : '', st.surah, pct, st.error, all.length].join('|');
      if (top !== paintedTop) {
        paintedTop = top;
        $('#dSum', el).innerHTML = have ?
          '<b>' + kn(have) + '</b> ژ ' + kn(sizes.filter(Boolean).length) + ' سوورەتان ل سەر مۆبایلێ نە <small>· ' + size(savedBytes) + '</small>' :
          'هێشتا چ سوورەت نەهاتینە دابەزاندن.';
        var prog = $('#dProg', el);
        prog.hidden = !mine;
        if (mine) {
          $('.dl-bar i', prog).style.width = pct + '%';
          $('small', prog).textContent = 'سوورەتا ' + Q.plainName(st.surah) + ' دهێتە دابەزاندن · ' +
            kn(Math.min(st.done + 1, st.total)) + ' ژ ' + kn(st.total) + ' · ' + kn(pct) + '٪';
        }
        var btns = '';
        if (mine) btns = '<button class="btn" data-do="stop">' + icon('close') + 'راوەستاندن</button>';
        else if (st.running) {
          btns = '<p class="note small">نوکە ' + (st.rid === 'taf' ? 'تەفسیرا دەنگی' : 'سوورەتێن ' + esc(P.reciter(st.rid).name)) + ' دهێنە دابەزاندن.</p>' +
            '<button class="btn" data-do="stop">' + icon('close') + 'راوەستاندن</button>';
        } else {
          if (all.length) btns += '<button class="btn btn-primary" data-do="all">' + icon('download') + 'هەمی سوورەتان دابەزینە <small>' + size(sum(all)) + '</small></button>';
          if (amma.length && amma.length < all.length) btns += '<button class="btn" data-do="amma">' + icon('download') + 'جوزئا ٣٠ (عەمما) <small>' + size(sum(amma)) + '</small></button>';
          if (have) btns += '<button class="btn dl-del" data-do="del">ژێبرنا هەمییان</button>';
        }
        $('#dBtns', el).innerHTML = btns;
        var err = $('#dErr', el);
        err.hidden = !(st.error && !st.running);
        err.textContent = ERR[st.error] || '';
      }

      var list = [];
      for (s = 1; s <= 114; s++) {
        list.push(P.dl.isSaved(r.id, s) ? 'y' : mine && st.surah === s ? 'n' : (mine || fresh) && asked[s] ? 'w' :
          !sizes[s - 1] ? 'x' : '-');
      }
      var key = list.join('');
      if (key !== paintedList) {
        paintedList = key;
        $('#dList', el).innerHTML = Q.index.surahs.map(function (x, i) {
          var k = list[i];
          var act = k === 'y' ? '<button class="icon-btn dl-act saved" data-x="del" aria-label="ژێبرن">✓</button>'
            : k === 'n' ? '<span class="dl-act"><i class="spin"></i></span>'
            : k === 'w' ? '<span class="dl-act wait">…</span>'
            : k === 'x' ? '<span class="dl-act wait">–</span>'
            : '<button class="icon-btn dl-act" data-x="get" aria-label="دابەزاندن">' + icon('download') + '</button>';
          return '<div class="item dl-item" data-s="' + x.n + '"><span class="num">' + kn(x.n) + '</span>' +
            '<div class="main" data-x="play"><div class="title">' + esc(Q.plainName(x.n)) + '</div>' +
            '<div class="sub">' + (sizes[i] || r.taf ? size(sizes[i]) : 'ب دەنگێ ڤی قارئی نینە') + '</div></div>' + act + '</div>';
        }).join('');
      }
      $('#dNote', el).textContent = (native ? 'دابەزاندن بەردەوام دبیت دەمێ ئەپ گرتی ژی بیت. ' :
        'دەمێ دابەزاندن دچیت، ڤێ پەڕێ ڤەکری بهێلە. ') +
        'قەبارە مەزنە، باشترە ب Wi-Fi بیت.' + (st.free > 0 ? ' جهێ ڤالا ل سەر مۆبایلێ: ' + size(st.free) + '.' : '');
    }

    function get(list) {
      if (!list.length) return;
      list.forEach(function (s) { asked[s] = true; });
      askedAt = Date.now();
      P.dl.start(r.id, list).then(function () { setTimeout(paint, 300); });
      paintedTop = ''; paint();
    }
    $('#dRec', el).addEventListener('click', function () { P.reciterSheet(load); });
    $('#dMode', el).addEventListener('click', function (e) {
      var b = e.target.closest('[data-m]'); if (!b || b.dataset.m === mode) return;
      mode = b.dataset.m; load();
    });
    $('#dBtns', el).addEventListener('click', function (e) {
      var b = e.target.closest('[data-do]'); if (!b) return;
      var d = b.dataset.do;
      if (d === 'stop') { P.dl.cancel(); paintedTop = ''; setTimeout(paint, 300); }
      else if (d === 'all' || d === 'amma') {
        var list = d === 'all' ? missing(1, 114) : missing(78, 114), bytes = sum(list);
        if (bytes > 300e6) {
          P.confirm(kn(list.length) + ' سوورەت، ' + size(bytes) + '. ل سەر Wi-Fi باشترە. دەست پێ بکەی؟', 'بەلێ، دابەزینە',
            function () { get(list); });
        } else get(list);
      } else if (d === 'del') {
        P.confirm((r.taf ? 'هەمی تەفسیرا دەنگی' : 'هەمی سوورەتێن ' + r.name) + ' ژ مۆبایلێ ژێببەی؟', 'بەلێ، ژێببە', function () {
          P.dl.remove(r.id, 0).then(function () { paintedTop = paintedList = ''; paint(); });
        });
      }
    });
    $('#dList', el).addEventListener('click', function (e) {
      var b = e.target.closest('[data-x]'); if (!b) return;
      var s = parseInt(b.closest('.dl-item').dataset.s, 10), x = b.dataset.x;
      if (x === 'get') get([s]);
      else if (x === 'play') {
        if (!r.taf && r.id !== P.settings.reciter) P.setSetting('reciter', r.id);
        if (r.taf && P.settings.recTaf === false) P.setSetting('recTaf', true);
        P.save('recPicked', true);
        P.rec.play(s, 1);
      } else if (x === 'del') {
        var st = P.dl.state();
        if (st.running && st.rid === r.id) { P.toast('پشتی دابەزاندنێ دشێی ژێببەی.'); return; }
        P.confirm('سوورەتا ' + Q.plainName(s) + ' ژ مۆبایلێ ژێببەی؟', 'بەلێ، ژێببە', function () {
          P.dl.remove(r.id, s).then(function () { paintedTop = paintedList = ''; paint(); });
        });
      }
    });

    load();
    timer = setInterval(function () { if (!document.hidden) paint(); }, 500);
    if (!native && navigator.storage && navigator.storage.estimate) {
      navigator.storage.estimate().then(function (e) { ws.free = Math.max(0, (e.quota || 0) - (e.usage || 0)); });
    }
    return function () { clearInterval(timer); };
  };
})();
