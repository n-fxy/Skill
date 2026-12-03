/* Listening to the Quran: 17 reciters from mp3quran.net, one surah file at a time (or the copy saved by js/downloads.js). data/rec/<id>.json holds
   when each ayah starts in those files, so the screen can follow the ayah being read and start from any ayah.
   In the Android app a native service plays (also with the screen off); on the web an <audio> element does. */
(function () {
  'use strict';
  var P = window.Pawan, Q = P.Q, $ = P.$, esc = P.esc, icon = P.icon, kn = P.kn;
  var N = window.PawanNative, native = !!(P.hasNative() && N && N.recPlay);
  var CDN = 'https://cdn.mp3quran.net/audio/';

  P.RECITERS = [
    { id: 'raad', name: 'رەعد محەمەد کوردی', dir: 'raad-kurdi/r1/', kurd: true },
    { id: 'alafasy', name: 'مشاری ڕاشد العفاسی', dir: 'mishary-alafasy/r1/' },
    { id: 'maher', name: 'ماهر المعیقلی – مرتل', dir: 'maher-muaiqly/r1/' },
    { id: 'maher2', name: 'ماهر المعیقلی – مجود', dir: 'maher-muaiqly/r3/' },
    { id: 'alijaber', name: 'علی جابر', dir: 'ali-jaber/r1/' },
    { id: 'ayyub', name: 'محمد أیوب', dir: 'muhammad-ayyub/r1/' },
    { id: 'bukhatir', name: 'صلاح بو خاطر', dir: 'salah-bukhatir/r1/' },
    { id: 'abdulbasit', name: 'عبدالباسط عبدالصمد', dir: 'abdulbasit-abdulsamad/r3/' },
    { id: 'husary', name: 'محمود خلیل الحصری', dir: 'mahmoud-husary/r1/' },
    { id: 'minshawi', name: 'محمد صدیق المنشاوی', dir: 'muhammad-minshawi/r1/' },
    { id: 'sudais', name: 'عبدالرحمن السدیس', dir: 'abdulrahman-sudais/r1/' },
    { id: 'ghamdi', name: 'سعد الغامدی', dir: 'saad-ghamdi/r1/' },
    { id: 'dosari', name: 'یاسر الدوسری', dir: 'yasser-dosari/r1/' },
    { id: 'shatri', name: 'ئەبوبەکر الشاطری', dir: 'abubakr-shatri/r1/' },
    { id: 'ajmi', name: 'ئەحمەد العجمی', dir: 'ahmad-ajmi/r1/' },
    { id: 'qatami', name: 'ناصر القطامی', dir: 'nasser-qatami/r1/' },
    { id: 'abbad', name: 'فارس عباد', dir: 'fares-abbad/r1/' }
  ];
  P.reciter = function (id) {
    var want = id || P.settings.reciter;
    return P.RECITERS.filter(function (r) { return r.id === want; })[0] || P.RECITERS[0];
  };

  // ---------- ayah timings ----------
  var TABLE = {}, SIZES = {}, LOADING = {};
  function loadTimes(rid) {
    if (rid in TABLE) return Promise.resolve(TABLE[rid]);
    if (!LOADING[rid]) {
      LOADING[rid] = fetch('data/rec/' + rid + '.json')
        .then(function (r) { if (!r.ok) throw new Error('rec'); return r.json(); })
        .then(function (d) { TABLE[rid] = d.t; SIZES[rid] = d.s || null; return d.t; })
        .catch(function () { return null; })
        .then(function (t) { delete LOADING[rid]; return t; });
    }
    return LOADING[rid];
  }
  /** File size of each surah (bytes), for the downloads screen. */
  P.recSizes = function (rid) { return loadTimes(rid).then(function () { return SIZES[rid] || null; }); };
  function startsOf(rid, surah) { var t = TABLE[rid]; return t ? t[surah - 1] || null : null; }
  /** Where an ayah starts in its surah file (ms); null when not known yet. */
  function msOf(rid, surah, ayah) {
    if (!(rid in TABLE)) return null;
    var s = startsOf(rid, surah);
    return ayah > 1 && s ? s[ayah - 1] : 0;
  }
  function ayahAt(rid, surah, pos) {
    var s = startsOf(rid, surah);
    if (!s || pos < 0) return 0;
    var lo = 0, hi = s.length - 1, t = pos + 120;
    if (t < s[0]) return 1;
    while (lo < hi) { var mid = (lo + hi + 1) >> 1; if (s[mid] <= t) lo = mid; else hi = mid - 1; }
    return lo + 1;
  }

  // ---------- state shared with the screens ----------
  var st = P.recState = { active: false, playing: false, buffering: false, surah: 0, ayah: 0, rid: '' };
  var subs = [], startedAt = 0;
  P.onRec = function (fn) {
    subs.push(fn);
    return function () { subs = subs.filter(function (f) { return f !== fn; }); };
  };
  function emit() {
    document.body.classList.toggle('rec-on', st.active);
    subs.slice().forEach(function (f) { try { f(st); } catch (e) {} });
    paintBar();
  }
  function apply(s) {
    // the service needs a moment to start: an early "not active" is not the end
    if (!s.active && !s.failed && st.active && Date.now() - startedAt < 6000) return;
    if (s.rid && s.rid !== st.rid) { st.rid = s.rid; loadTimes(s.rid).then(emit); }
    var a = s.active ? ayahAt(st.rid, s.surah, s.pos) : 0;
    // until the timings are here keep the ayah asked for; a surah without timings shows none
    if (s.active && !a && s.surah === st.surah && !TABLE[st.rid]) a = st.ayah;
    var changed = s.active !== st.active || s.playing !== st.playing || s.buffering !== st.buffering ||
      s.surah !== st.surah || a !== st.ayah;
    if (s.failed && st.active && !s.active) P.toast('دەنگ نەهات. ئینتەرنێتێ بپشکنە، یان سوورەتێ بۆ بێ ئینتەرنێت دابەزینە.', 5000);
    st.active = s.active; st.playing = s.playing; st.buffering = s.buffering; st.surah = s.surah; st.ayah = a;
    if (!s.active) poll(false);
    if (changed) emit();
  }

  // ---------- Android: the native service ----------
  var timer = null;
  function poll(on) {
    if (on && !timer) timer = setInterval(tick, 400);
    if (!on && timer) { clearInterval(timer); timer = null; }
  }
  function tick() {
    if (document.hidden) return;
    var s; try { s = JSON.parse(N.recState()); } catch (e) { return; }
    apply(s);
  }

  // ---------- web: an <audio> element ----------
  var au = null, pendingMs = 0;
  function audio() {
    if (au) return au;
    au = new Audio(); au.preload = 'auto';
    var upd = function () {
      if (!au.getAttribute('src')) return; // stopped
      apply({ active: true, playing: !au.paused, buffering: au.readyState < 3 && !au.paused, surah: st.surah,
        pos: au.currentTime * 1000, rid: st.rid });
    };
    au.addEventListener('loadedmetadata', function () { if (pendingMs) { au.currentTime = pendingMs / 1000; pendingMs = 0; } });
    ['timeupdate', 'playing', 'pause', 'waiting', 'seeked'].forEach(function (e) { au.addEventListener(e, upd); });
    au.addEventListener('ended', function () {
      if (P.settings.recAuto !== false && st.surah < 114) P.rec.play(st.surah + 1, 1); else P.rec.stop();
    });
    au.addEventListener('error', function () {
      if (!au.getAttribute('src')) return;
      P.toast('دەنگ نەهات. ئینتەرنێتێ بپشکنە، یان سوورەتێ بۆ بێ ئینتەرنێت دابەزینە.', 5000); P.rec.stop();
    });
    return au;
  }
  function webSeek(ms) {
    var a = audio();
    if (a.readyState >= 1) a.currentTime = ms / 1000; else pendingMs = ms;
  }

  // ---------- commands ----------
  P.rec = {
    /** Plays a surah from an ayah with the chosen reciter. */
    play: function (surah, ayah) {
      surah = Math.max(1, Math.min(114, surah)); ayah = ayah || 1;
      var r = P.reciter();
      startedAt = Date.now();
      st.active = true; st.playing = true; st.buffering = true; st.surah = surah; st.ayah = ayah; st.rid = r.id;
      emit();
      if (!Q.index) Q.loadIndex().then(emit);
      var url = CDN + r.dir, ms = msOf(r.id, surah, ayah);
      if (native) {
        Promise.all([loadTimes(r.id), Q.loadIndex()]).then(function () {
          N.recPlay(JSON.stringify({ base: url, rid: r.id, name: r.name, surah: surah, ms: msOf(r.id, surah, ayah) || 0,
            auto: P.settings.recAuto !== false, names: Q.index.surahs.map(function (x) { return Q.plainName(x.n); }) }));
          poll(true);
        });
      } else {
        // the phone only lets a tap start sound, so this starts now and finds the ayah afterwards
        var a = audio();
        pendingMs = ms || 0;
        // a surah saved for offline listening is answered by sw.js from the browser's storage
        a.src = url + ('00' + surah).slice(-3) + '.mp3' + (P.dl && P.dl.isSaved(r.id, surah) ? '?saved=1' : '');
        var pr = a.play(); if (pr && pr.catch) pr.catch(function () {});
        if (ms === null) loadTimes(r.id).then(function () { var m = msOf(r.id, surah, ayah); if (m && st.surah === surah) webSeek(m); });
      }
      if (ayah > 1 && TABLE[r.id] && !startsOf(r.id, surah)) P.toast('ل ڤێ سوورەتێ ژ دەستپێکێ دهێتە خواندن', 3500);
    },
    toggle: function () {
      if (!st.active) return;
      st.playing = !st.playing; emit();
      if (native) N.recCmd('toggle', 0);
      else if (au) { if (au.paused) { var pr = au.play(); if (pr && pr.catch) pr.catch(function () {}); } else au.pause(); }
    },
    pause: function () { if (st.active && st.playing) P.rec.toggle(); },
    stop: function () {
      if (native) N.recCmd('stop', 0);
      else if (au) { au.pause(); au.removeAttribute('src'); au.load(); }
      st.active = false; st.playing = false; st.buffering = false; st.ayah = 0;
      poll(false); emit();
    },
    /** Next (+1) or previous (-1) ayah. */
    step: function (d) {
      if (!st.active) return;
      var s = startsOf(st.rid, st.surah), a = st.ayah + d;
      if (!s || a > s.length) { if (d > 0 && st.surah < 114) P.rec.play(st.surah + 1, 1); else if (!s) P.rec.seek(0); return; }
      if (a < 1) { if (st.surah > 1 && startsOf(st.rid, st.surah - 1)) P.rec.play(st.surah - 1, startsOf(st.rid, st.surah - 1).length); else P.rec.seek(0); return; }
      st.ayah = a; emit();
      P.rec.seek(a === 1 ? 0 : s[a - 1]);
    },
    seek: function (ms) {
      if (native) N.recCmd('seek', ms); else webSeek(ms);
    },
    /** The chosen reciter changed: go on with the same ayah. */
    reciterChanged: function () { if (st.active) P.rec.play(st.surah, st.ayah || 1); }
  };

  /** The list of reciters; picking one saves it (and calls done). */
  P.reciterSheet = function (done) {
    var cur = P.reciter().id;
    P.openSheet('<h3>' + icon('listen') + ' قارئ</h3><div class="acts reciters">' + P.RECITERS.map(function (r) {
      return '<button class="act" data-r="' + r.id + '" aria-pressed="' + (r.id === cur) + '">' + icon('listen') +
        '<span class="spacer">' + esc(r.name) + '</span>' + (r.kurd ? '<span class="tag">کورد</span>' : '') +
        (P.dl && P.dl.count(r.id) ? '<span class="tag saved">' + icon('download') + kn(P.dl.count(r.id)) + '</span>' : '') +
        (r.id === cur ? '<b class="ok">✓</b>' : '') + '</button>';
    }).join('') + '</div><p class="note small">دەنگ ژ ئینتەرنێتێ دهێت (mp3quran.net)، یان ژ سوورەتێن تە دابەزاندین.</p>' +
      (P.dl && P.dl.supported && !/^#\/downloads/.test(location.hash) ?
        '<a class="act" href="#/downloads">' + icon('download') + '<span class="spacer">دابەزاندن بۆ گوهداریکرنا بێ ئینتەرنێت</span>' + icon('chev') + '</a>' : ''), function (sh) {
      sh.addEventListener('click', function (e) {
        if (e.target.closest('a[href]')) { P.closeSheet(); return; }
        var b = e.target.closest('[data-r]'); if (!b) return;
        var changed = b.dataset.r !== P.settings.reciter;
        P.setSetting('reciter', b.dataset.r); P.save('recPicked', true);
        P.closeSheet();
        if (changed) P.rec.reciterChanged();
        if (done) done();
      });
    });
  };

  // ---------- a player bar on every screen ----------
  var bar = document.createElement('div');
  bar.className = 'rec-bar'; bar.hidden = true;
  bar.innerHTML = '<button class="rb-play" type="button" aria-label="خواندن / راوەستان"></button>' +
    '<button class="rb-info" type="button"><b></b><small></small></button>' +
    '<button class="rb-prev" type="button" aria-label="ئایەتا بەری">' + icon('prev') + '</button>' +
    '<button class="rb-next" type="button" aria-label="ئایەتا پشتی">' + icon('next') + '</button>' +
    '<button class="rb-x" type="button" aria-label="داخستن">' + icon('close') + '</button>';
  document.body.appendChild(bar);
  var shown = '';
  function paintBar() {
    bar.hidden = !st.active;
    if (!st.active || !Q.index) return;
    var key = [st.playing, st.buffering].join();
    if (key !== shown) {
      shown = key;
      $('.rb-play', bar).innerHTML = st.playing && st.buffering ? '<i class="spin"></i>' : icon(st.playing ? 'pause' : 'play');
    }
    $('.rb-info b', bar).textContent = 'سوورەتا ' + Q.plainName(st.surah) + (st.ayah ? ' – ئایەتا ' + kn(st.ayah) : '');
    $('.rb-info small', bar).textContent = P.reciter(st.rid).name;
  }
  $('.rb-play', bar).addEventListener('click', function () { P.rec.toggle(); });
  $('.rb-prev', bar).addEventListener('click', function () { P.rec.step(-1); });
  $('.rb-next', bar).addEventListener('click', function () { P.rec.step(1); });
  $('.rb-x', bar).addEventListener('click', function () { P.rec.stop(); });
  $('.rb-info', bar).addEventListener('click', function () {
    var m = /^#\/surah\/(\d+)/.exec(location.hash);
    if (m && +m[1] === st.surah) P.reciterSheet(); else location.hash = '#/surah/' + st.surah + (st.ayah > 1 ? '?a=' + st.ayah : '');
  });

  // the app may have been closed while the service went on playing
  if (native) {
    Q.loadIndex().then(tick).then(function () { if (st.active) poll(true); });
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) return;
      tick();
      if (st.active) poll(true);
    });
  }
})();
