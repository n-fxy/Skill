/* Shared helpers: storage, settings, digits, dates, sheet, toast, native bridge. */
(function () {
  'use strict';
  var P = window.Pawan = {};

  P.$ = function (s, r) { return (r || document).querySelector(s); };
  P.$$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  P.esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  P.icon = function (id) { return '<svg aria-hidden="true"><use href="#i-' + id + '"/></svg>'; };

  var KD = '٠١٢٣٤٥٦٧٨٩';
  P.kn = function (v) { return String(v).replace(/\d/g, function (d) { return KD[d]; }); };

  // ---------- storage (never throws) ----------
  P.load = function (key, fallback) {
    try { var v = localStorage.getItem('pawan.' + key); return v == null ? fallback : JSON.parse(v); } catch (e) { return fallback; }
  };
  P.save = function (key, value) {
    try { localStorage.setItem('pawan.' + key, JSON.stringify(value)); } catch (e) {}
  };

  var DEFAULTS = {
    theme: 'auto', trans: 't4', arSize: 27, trSize: 16, showTr: true, clock: 12,
    city: 'duhok', lat: 36.8669, lng: 42.9503, place: 'دهۆک',
    method: 'KRD', asr: 'shafii', hijriAdj: '-1', adj: { fajr: 0, sunrise: 0, dhuhr: 0, asr: 0, maghrib: 0, isha: 0 },
    adhan: { fajr: 'adhan', dhuhr: 'adhan', asr: 'adhan', maghrib: 'adhan', isha: 'adhan' }, voice: 'raad',
    loud: true
  };
  P.settings = Object.assign({}, DEFAULTS, P.load('settings', {}));
  P.settings.adj = Object.assign({}, DEFAULTS.adj, P.settings.adj || {});
  P.settings.adhan = Object.assign({}, DEFAULTS.adhan, P.settings.adhan || {});
  // Raad Kurdi became the default voice in 3.3; keep any voice the user picked on purpose
  if (!P.settings.voiceChosen && P.settings.voice === 'v1') P.settings.voice = 'raad';
  if (P.settings.voice === 'azeez') P.settings.voice = 'raad'; // removed in 3.9
  // 5.0: the times of the Kurdistan mosques became the default; MWL was the default before, so it moves too,
  // unless the user had set minutes of their own
  if (!P.settings.krd) {
    var own = Object.keys(P.settings.adj).some(function (k) { return P.settings.adj[k]; });
    if (P.settings.method === 'MWL' && !own) P.settings.method = 'KRD';
    P.settings.krd = 1;
    P.save('settings', P.settings);
  }
  // since 5.0 Tafsira Sanahi is the only text under the ayahs; "none" (hidden) is kept
  if (P.settings.trans !== 'none') P.settings.trans = 't4';
  delete P.settings.trBadini;
  delete P.settings.hijriLock; // 5.8 (a notification); the app keeps the setting now
  P.setSetting = function (k, v) {
    P.settings[k] = v; P.save('settings', P.settings);
    if (k === 'theme') P.applyTheme();
    if (k === 'arSize' || k === 'trSize') P.applySizes();
    if (['lat', 'lng', 'place', 'method', 'asr', 'adj', 'adhan', 'voice', 'loud'].indexOf(k) > -1) P.syncAdhan();
    if (k === 'hijriAdj') P.syncHijriLock();
  };

  // ---------- adhan (Android app only) ----------
  P.hasNative = function () { return !!(window.PawanNative && window.PawanNative.setAdhanConfig); };
  P.syncAdhan = function () {
    if (!P.hasNative()) return null;
    var s = P.settings;
    try {
      return JSON.parse(window.PawanNative.setAdhanConfig(JSON.stringify({ lat: s.lat, lng: s.lng, place: s.place, method: s.method, asr: s.asr, adj: s.adj, modes: s.adhan, voice: s.voice, loud: s.loud !== false })));
    } catch (e) { return null; }
  };
  /** The Hijri date under the lock-screen clock (Android app only): written into the lock-screen wallpaper when
   *  chosen (views.js, settings). The app keeps the day setting too, for the nightly update. */
  P.hijriLockSupported = function () { return !!(window.PawanNative && window.PawanNative.setHijriLock); };
  P.hijriLock = function (change) {
    if (!P.hijriLockSupported()) return null;
    try {
      if (change) window.PawanNative.setHijriLock(JSON.stringify(change));
      return JSON.parse(window.PawanNative.hijriLockState());
    } catch (e) { return null; }
  };
  P.syncHijriLock = function () { P.hijriLock({ adj: parseInt(P.settings.hijriAdj, 10) || 0 }); };
  P.adhanStatus = function () {
    if (!P.hasNative()) return null;
    try { return JSON.parse(window.PawanNative.adhanStatus()); } catch (e) { return null; }
  };
  P.applyTheme = function () {
    var t = P.settings.theme, el = document.documentElement;
    if (t === 'light' || t === 'dark') el.setAttribute('data-theme', t); else el.removeAttribute('data-theme');
    P.syncSystemColors();
  };
  // colours of the strips the Android app draws behind the status bar and navigation bar
  function hex(c) {
    var m = String(c).match(/\d+(\.\d+)?/g); if (!m || m.length < 3) return null;
    return '#' + m.slice(0, 3).map(function (v) { return ('0' + Math.round(+v).toString(16)).slice(-2); }).join('');
  }
  P.syncSystemColors = function () {
    var N = window.PawanNative; if (!N || !N.setSystemColors) return;
    var hero = document.querySelector('.hero'), tabs = document.getElementById('tabs');
    var top = hero ? '#24519f' : '#1f4796';
    if (document.getElementById('splash')) { try { N.setSystemColors('#163a80', '#0b1d45'); } catch (e) {} return; }
    var reading = document.body.classList.contains('reading');
    var bottom = hex(getComputedStyle(reading ? document.body : tabs).backgroundColor) || '#ffffff';
    try { N.setSystemColors(top, bottom); } catch (e) {}
  };
  P.applySizes = function () {
    document.documentElement.style.setProperty('--ar-size', P.settings.arSize + 'px');
    document.documentElement.style.setProperty('--tr-size', P.settings.trSize + 'px');
  };

  // ---------- "our pages": fill in the links (empty ones are hidden) ----------
  P.SOCIAL = [
    ['facebook', 'فەیسبووک', '#1877f2', ''],
    ['instagram', 'ئینستاگرام', '#e1306c', 'https://www.instagram.com/groupepawan'],
    ['tiktok', 'تیکتۆک', '#111111', 'https://www.tiktok.com/@pawan_group'],
    ['youtube', 'یوتیوب', '#e62117', 'https://www.youtube.com/@pawangrop'],
    ['telegram', 'تێلێگرام', '#2aa3df', ''],
    ['whatsapp', 'واتسئاپ', '#25d366', '']
  ];
  P.socialHtml = function () {
    var on = P.SOCIAL.filter(function (x) { return x[3]; });
    if (!on.length) return '';
    return '<div class="social">' + on.map(function (x) {
      return '<a class="soc" href="#" data-url="' + P.esc(x[3]) + '"><i style="background:' + x[2] + '"></i>' + x[1] + '</a>';
    }).join('') + '</div>';
  };
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('.soc[data-url]');
    if (a) { e.preventDefault(); P.openExternal(a.getAttribute('data-url')); }
  });

  // ---------- dates ----------
  P.MONTHS = ['کانوونا دووێ', 'شوبات', 'ئادار', 'نیسان', 'گولان', 'حزیران', 'تیرمەه', 'تەباخ', 'ئەیلوول', 'چریا ئێکێ', 'چریا دووێ', 'کانوونا ئێکێ'];
  P.DAYS = ['یەکشەمب', 'دووشەمب', 'سێشەمب', 'چارشەمب', 'پێنجشەمب', 'ئەینی', 'شەمبی'];
  P.HIJRI = ['محرم', 'صفر', 'ربيع الأول', 'ربيع الآخر', 'جمادى الأولى', 'جمادى الآخرة', 'رجب', 'شعبان', 'رمضان', 'شوال', 'ذو القعدة', 'ذو الحجة'];
  P.gregorian = function (d) {
    return P.DAYS[d.getDay()] + '، ' + P.kn(d.getDate()) + ' ' + P.MONTHS[d.getMonth()] + ' ' + P.kn(d.getFullYear());
  };
  /** The day to look up in the Umm al-Qura calendar: Iraq and Kurdistan are often a day behind it (setting). */
  P.hijriDay = function (d) { return new Date(d.getTime() + (parseInt(P.settings.hijriAdj, 10) || 0) * 86400000); };
  P.hijri = function (d) {
    try {
      var parts = new Intl.DateTimeFormat('en-u-ca-islamic-umalqura', { day: 'numeric', month: 'numeric', year: 'numeric' }).formatToParts(P.hijriDay(d));
      var o = {}; parts.forEach(function (p) { o[p.type] = p.value; });
      var y = parseInt(o.year, 10), m = parseInt(o.month, 10), day = parseInt(o.day, 10);
      if (!y || !m || !day) return '';
      return P.kn(day) + ' ' + P.HIJRI[m - 1] + ' ' + P.kn(y) + ' ک';
    } catch (e) { return ''; }
  };
  P.fmtTime = function (date) {
    var h = date.getHours(), m = date.getMinutes();
    if (P.settings.clock === 12) { h = h % 12; if (h === 0) h = 12; }
    return P.kn(h) + ':' + P.kn(m < 10 ? '0' + m : m);
  };
  P.fmtLeft = function (ms) {
    var mins = Math.max(0, Math.ceil(ms / 60000)), h = Math.floor(mins / 60), m = mins % 60;
    if (h && m) return P.kn(h) + ' دەمژمێر و ' + P.kn(m) + ' خولەک مایە';
    if (h) return P.kn(h) + ' دەمژمێر مایە';
    return P.kn(m) + ' خولەک مایە';
  };

  // ---------- search normalisation (Arabic + Kurdish) ----------
  P.norm = function (s) {
    return String(s || '')
      .replace(/[ؐ-ًؚ-ٰٟۖ-ۭ࣓-ࣿـ‌‍]/g, '')
      .replace(/[ٱأإآ]/g, 'ا').replace(/[يىێ]/g, 'ی').replace(/ك/g, 'ک').replace(/[ةەھ]/g, 'ه')
      .replace(/ۆ/g, 'و').replace(/ڕ/g, 'ر').replace(/ڵ/g, 'ل').replace(/ؤ/g, 'و').replace(/ئ/g, 'ی')
      .toLowerCase();
  };

  // ---------- toast ----------
  var tt;
  P.toast = function (msg, ms) {
    var t = P.$('#toast'); t.textContent = msg; t.classList.add('show');
    clearTimeout(tt); tt = setTimeout(function () { t.classList.remove('show'); }, ms || 2200);
  };

  // ---------- bottom sheet: slides up, slides down, and can be pulled down to close ----------
  var shGone = 0, shSwap = 0;
  P.openSheet = function (html, onReady) {
    var sh = P.$('#sheet'), bd = P.$('#sheetBackdrop');
    var wasUp = !sh.hidden && !sh.classList.contains('closing');
    clearTimeout(shGone);
    sh.classList.remove('closing', 'drag'); sh.style.transform = ''; bd.style.opacity = '';
    sh.innerHTML = '<div class="grab"></div>' + html;
    sh.onclick = null; // one element for every sheet: the last one's taps go with it
    sh.scrollTop = 0;
    if (sh.hidden) {
      sh.hidden = false; bd.hidden = false;
      void sh.offsetHeight; // laid out below the screen first, so it slides up from there
    }
    sh.classList.add('on'); bd.classList.add('on');
    if (wasUp) {
      // another sheet in its place: its content comes in softly
      sh.classList.remove('swap'); void sh.offsetWidth; sh.classList.add('swap');
      clearTimeout(shSwap); shSwap = setTimeout(function () { sh.classList.remove('swap'); }, 300);
    }
    if (onReady) onReady(sh);
  };
  P.confirm = function (text, yesLabel, onYes) {
    P.openSheet('<h3>' + P.esc(text) + '</h3><div class="row" style="gap:10px">' +
      '<button class="btn btn-primary" data-yes style="flex:1">' + P.esc(yesLabel) + '</button>' +
      '<button class="btn" data-no style="flex:1">نە</button></div>', function (sh) {
      P.$('[data-yes]', sh).addEventListener('click', function () { P.closeSheet(); onYes(); });
      P.$('[data-no]', sh).addEventListener('click', P.closeSheet);
    });
  };
  P.closeSheet = function () {
    var sh = P.$('#sheet'), bd = P.$('#sheetBackdrop');
    if (sh.hidden || sh.classList.contains('closing')) return false;
    sh.classList.add('closing'); sh.classList.remove('on', 'drag', 'swap'); sh.style.transform = '';
    bd.classList.remove('on'); bd.style.opacity = '';
    clearTimeout(shGone);
    shGone = setTimeout(function () {
      sh.hidden = true; bd.hidden = true; sh.innerHTML = ''; sh.classList.remove('closing');
    }, 280);
    return true;
  };
  /** Pulling the sheet down (from its top, or anywhere when it is scrolled to the top) closes it. */
  P.sheetDrag = function () {
    var sh = P.$('#sheet'), bd = P.$('#sheetBackdrop');
    var x0 = 0, y0 = 0, t0 = 0, dy = 0, maybe = false, on = false;
    sh.addEventListener('touchstart', function (e) {
      maybe = false; on = false;
      if (sh.classList.contains('closing') || e.touches.length !== 1) return;
      if (e.target.closest('input, textarea, select')) return;
      var t = e.touches[0];
      maybe = t.clientY - sh.getBoundingClientRect().top < 48 || sh.scrollTop <= 0;
      x0 = t.clientX; y0 = t.clientY; t0 = Date.now(); dy = 0;
    }, { passive: true });
    sh.addEventListener('touchmove', function (e) {
      if (!maybe) return;
      var t = e.touches[0], d = t.clientY - y0;
      if (!on) {
        if (Math.abs(t.clientX - x0) > Math.abs(d) || d < -6) { maybe = false; return; }
        if (d < 10 || sh.scrollTop > 0) return;
        on = true; sh.classList.add('drag'); y0 += 10; d -= 10;
      }
      dy = Math.max(0, d);
      sh.style.transform = 'translateY(' + dy + 'px)';
      bd.style.opacity = String(Math.max(0, 1 - dy / sh.offsetHeight));
      if (e.cancelable) e.preventDefault();
    }, { passive: false });
    var end = function () {
      if (!on) { maybe = false; return; }
      on = false; maybe = false;
      var fast = dy / Math.max(1, Date.now() - t0) > 0.5 && dy > 40;
      sh.classList.remove('drag');
      if (dy > sh.offsetHeight * 0.25 || fast) P.closeSheet();
      else { sh.style.transform = ''; bd.style.opacity = ''; }
    };
    sh.addEventListener('touchend', end);
    sh.addEventListener('touchcancel', end);
  };

  // ---------- choice buttons (.seg): a filled marker slides to the chosen one ----------
  // Every .seg marks its choice with aria-pressed; this follows those changes wherever they are made.
  function placeSeg(seg) {
    var bs = Array.prototype.filter.call(seg.children, function (c) { return c.tagName === 'BUTTON'; });
    var i = -1;
    bs.forEach(function (b, k) { if (b.getAttribute('aria-pressed') === 'true') i = k; });
    seg.style.setProperty('--n', bs.length || 1);
    if (i >= 0) seg.style.setProperty('--i', i);
    seg.classList.toggle('picked', i >= 0);
    // no slide the first time it is shown: it is just there
    if (!seg.classList.contains('ready')) requestAnimationFrame(function () { requestAnimationFrame(function () { seg.classList.add('ready'); }); });
  }
  P.placeSegs = function (root) { Array.prototype.forEach.call((root || document).querySelectorAll('.seg'), placeSeg); };
  if (window.MutationObserver) {
    new MutationObserver(function (list) {
      var segs = [];
      list.forEach(function (m) {
        var t = m.target;
        if (m.type === 'attributes') { if (t.parentNode && t.parentNode.classList && t.parentNode.classList.contains('seg')) segs.push(t.parentNode); }
        else if (t.querySelectorAll) Array.prototype.forEach.call(t.querySelectorAll('.seg'), function (s) { segs.push(s); });
      });
      segs.filter(function (s, k) { return segs.indexOf(s) === k; }).forEach(placeSeg);
    }).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['aria-pressed'] });
  }

  // ---------- native bridge (Android); falls back to web APIs ----------
  var N = window.PawanNative;
  P.share = function (text) {
    if (N && N.share) return N.share(text);
    if (navigator.share) return navigator.share({ text: text }).catch(function () {});
    P.copy(text);
  };
  P.copy = function (text) {
    if (N && N.copy) { N.copy(text); P.toast('هاتە کۆپیکرن ✓'); return; }
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(function () { P.toast('هاتە کۆپیکرن ✓'); }, function () {});
  };
  P.vibrate = function (ms) { try { if (navigator.vibrate) navigator.vibrate(ms); } catch (e) {} };
  P.openExternal = function (url) {
    if (N && N.openUrl) N.openUrl(url); else window.open(url, '_blank');
  };
})();
