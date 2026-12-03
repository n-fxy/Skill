/* Saving recitations on the phone, to listen without internet.
   Android app: DownloadService keeps the files and ReciteService plays them. Web app: the browser's Cache Storage
   ("pawan-rec"), and sw.js answers the player's "?saved" requests from it. The screen is #/downloads. */
(function () {
  'use strict';
  var P = window.Pawan, Q = P.Q, $ = P.$, $$ = P.$$, esc = P.esc, icon = P.icon, kn = P.kn;
  var N = window.PawanNative, native = !!(P.hasNative() && N && N.dlStart);
  var CDN = 'https://cdn.mp3quran.net/audio/', CACHE = 'pawan-rec';
  var webOk = !native && 'caches' in window && 'serviceWorker' in navigator && window.isSecureContext;

  function pad(s) { return ('00' + s).slice(-3); }
  function fileUrl(r, s) { return CDN + r.dir + pad(s) + '.mp3'; }
  function names() { return Q.index.surahs.map(function (x) { return Q.plainName(x.n); }); }

  // saved surahs per reciter, in memory so the player knows at once (on iPhone only a tap may start the sound)
  var SAVED = {};
  function mark(rid, s, on) { var m = SAVED[rid] = SAVED[rid] || {}; if (on) m[s] = true; else delete m[s]; }

  // ---------- web: Cache Storage ----------
  var ws = { running: false, rid: '', surah: 0, done: 0, total: 0, got: 0, size: 0, error: '' };
  var wq = [], wgen = 0, wctrl = null;

  function webRefresh() {
    return caches.open(CACHE).then(function (c) { return c.keys(); }).then(function (reqs) {
      SAVED = {};
      reqs.forEach(function (q) {
        P.RECITERS.forEach(function (r) {
          var pre = CDN + r.dir;
          if (q.url.indexOf(pre) === 0) mark(r.id, parseInt(q.url.slice(pre.length), 10), true);
        });
      });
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
    var url = fileUrl(r, s), tries = 0;
    ws.surah = s;
    (function attempt() {
      ws.got = 0; ws.size = 0;
      wctrl = 'AbortController' in window ? new AbortController() : null;
      fetch(url, { mode: 'cors', cache: 'no-store', signal: wctrl && wctrl.signal }).then(function (res) {
        if (!res.ok) throw new Error('http ' + res.status);
        var len = +res.headers.get('Content-Length') || 0, body = res;
        ws.size = len;
        if (res.body && window.TransformStream) {
          body = new Response(res.body.pipeThrough(new TransformStream({
            transform: function (chunk, c) { ws.got += chunk.length; c.enqueue(chunk); }
          })), { headers: { 'Content-Type': 'audio/mpeg' } });
        }
        return caches.open(CACHE).then(function (c) {
          return c.put(url, body).then(function () {
            if (len && ws.got && ws.got !== len) { c.delete(url); throw new Error('short'); }
          });
        });
      }).then(function () {
        mark(r.id, s, true);
        if (my !== wgen) return;
        ws.done++;
        webNext(r, my);
      }).catch(function (e) {
        if (my !== wgen) return;
        if (e && (e.name === 'QuotaExceededError' || /quota/i.test(e.message || ''))) { webStop('space'); return; }
        if (++tries < 4) setTimeout(function () { if (my === wgen) attempt(); }, 3000 * tries);
        else webStop('net');
      });
    })();
  }
  function webRemove(rid, s) {
    var r = P.reciter(rid);
    return caches.open(CACHE).then(function (c) {
      if (s) return c.delete(fileUrl(r, s)).then(function () { mark(rid, s, false); });
      return c.keys().then(function (reqs) {
        return Promise.all(reqs.filter(function (q) { return q.url.indexOf(CDN + r.dir) === 0; })
          .map(function (q) { return c.delete(q); }));
      }).then(function () { SAVED[rid] = {}; });
    }).then(function () { return true; }, function () { return false; });
  }

  // ---------- the same calls for both ----------
  P.dl = {
    supported: native || webOk,
    isSaved: function (rid, s) { return !!(SAVED[rid] && SAVED[rid][s]); },
    count: function (rid) { return SAVED[rid] ? Object.keys(SAVED[rid]).length : 0; },
    /** Reads again what is saved (all reciters, or one). */
    refresh: function (rid) {
      if (native) {
        (rid ? [P.reciter(rid)] : P.RECITERS).forEach(function (r) {
          var list = []; try { list = JSON.parse(N.dlSaved(r.id)); } catch (e) {}
          SAVED[r.id] = {}; list.forEach(function (s) { mark(r.id, s, true); });
        });
        return Promise.resolve();
      }
      return webOk ? webRefresh() : Promise.resolve();
    },
    start: function (rid, list) {
      var r = P.reciter(rid);
      if (native) {
        return Q.loadIndex().then(function () {
          N.dlStart(JSON.stringify({ rid: r.id, base: CDN + r.dir, name: r.name, surahs: list }));
        });
      }
      if (webOk) webStart(r, list);
      return Promise.resolve();
    },
    cancel: function () { if (native) N.dlCancel(); else webCancel(); },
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
    var r = P.reciter(), sizes = null, timer = null, paintedTop = '', paintedList = '', lastDone = -1;
    var asked = {}, askedAt = 0; // what was asked here, shown as waiting until it is saved
    el.innerHTML = '<header class="bar"><button class="icon-btn" data-back aria-label="پاش">' + icon('back') + '</button>' +
      '<h1>دابەزاندنا قورئانێ</h1></header>' +
      '<div class="wrap">' +
        '<p class="note small dl-intro">سوورەتان ل سەر مۆبایلا خۆ دابەزینە، پاشان بێ ئینتەرنێت گوهداری بکە.</p>' +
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
      r = P.reciter(); sizes = null; paintedTop = paintedList = '';
      $('#dRec .spacer', el).textContent = r.name;
      Promise.all([P.recSizes(r.id), Q.loadIndex(), P.dl.refresh()]).then(function (v) {
        if (P.reciter().id !== r.id) return;
        sizes = v[0] || []; paint();
      });
    }
    function missing(from, to) {
      var out = [];
      for (var s = from; s <= to; s++) if (!P.dl.isSaved(r.id, s)) out.push(s);
      return out;
    }
    function sum(list) { return list.reduce(function (a, s) { return a + (sizes[s - 1] || 0); }, 0); }

    function paint() {
      if (!sizes || !Q.index) return;
      var st = P.dl.state(), mine = st.running && st.rid === r.id, have = P.dl.count(r.id);
      var fresh = Date.now() - askedAt < 3000; // the service takes a moment to start
      if (!st.running && !fresh) asked = {};
      if (st.done !== lastDone) { lastDone = st.done; if (mine || !st.running) P.dl.refresh(r.id); }
      var savedBytes = 0;
      for (var s = 1; s <= 114; s++) if (P.dl.isSaved(r.id, s)) savedBytes += sizes[s - 1] || 0;
      var all = missing(1, 114), amma = missing(78, 114);
      var pct = 0;
      if (mine) pct = Math.min(100, Math.floor((st.done + (st.size > 0 ? st.got / st.size : 0)) * 100 / Math.max(1, st.total)));

      var top = [have, savedBytes, mine, st.running && !mine ? st.rid : '', st.surah, pct, st.error, all.length].join('|');
      if (top !== paintedTop) {
        paintedTop = top;
        $('#dSum', el).innerHTML = have ?
          '<b>' + kn(have) + '</b> ژ ١١٤ سوورەتان ل سەر مۆبایلێ نە <small>· ' + size(savedBytes) + '</small>' :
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
          btns = '<p class="note small">نوکە سوورەتێن ' + esc(P.reciter(st.rid).name) + ' دهێنە دابەزاندن.</p>' +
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
        list.push(P.dl.isSaved(r.id, s) ? 'y' : mine && st.surah === s ? 'n' : (mine || fresh) && asked[s] ? 'w' : '-');
      }
      var key = list.join('');
      if (key !== paintedList) {
        paintedList = key;
        $('#dList', el).innerHTML = Q.index.surahs.map(function (x, i) {
          var k = list[i];
          var act = k === 'y' ? '<button class="icon-btn dl-act saved" data-x="del" aria-label="ژێبرن">✓</button>'
            : k === 'n' ? '<span class="dl-act"><i class="spin"></i></span>'
            : k === 'w' ? '<span class="dl-act wait">…</span>'
            : '<button class="icon-btn dl-act" data-x="get" aria-label="دابەزاندن">' + icon('download') + '</button>';
          return '<div class="item dl-item" data-s="' + x.n + '"><span class="num">' + kn(x.n) + '</span>' +
            '<div class="main" data-x="play"><div class="title">' + esc(Q.plainName(x.n)) + '</div>' +
            '<div class="sub">' + size(sizes[i]) + '</div></div>' + act + '</div>';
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
        P.confirm('هەمی سوورەتێن ' + r.name + ' ژ مۆبایلێ ژێببەی؟', 'بەلێ، ژێببە', function () {
          P.dl.remove(r.id, 0).then(function () { paintedTop = paintedList = ''; paint(); });
        });
      }
    });
    $('#dList', el).addEventListener('click', function (e) {
      var b = e.target.closest('[data-x]'); if (!b) return;
      var s = parseInt(b.closest('.dl-item').dataset.s, 10), x = b.dataset.x;
      if (x === 'get') get([s]);
      else if (x === 'play') {
        if (r.id !== P.settings.reciter) P.setSetting('reciter', r.id);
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
