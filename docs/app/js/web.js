/* Web version (iPhone and browsers): works offline, shows how to add Pawan to the home screen,
   plays the muezzin recordings, and calls the adhan at prayer time while the app is open.
   Inside the Android app none of this runs: the app does all of it natively. */
(function () {
  'use strict';
  var P = window.Pawan, $ = P.$;
  if (P.hasNative()) return;

  var ua = navigator.userAgent || '';
  var iOS = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  var android = /Android/i.test(ua);
  var standalone = window.navigator.standalone === true ||
    !!(window.matchMedia && window.matchMedia('(display-mode: standalone)').matches);
  P.web = { iOS: iOS, android: android, standalone: standalone };

  // ---------- offline: the worker keeps the app after the first visit ----------
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
    window.addEventListener('load', function () { navigator.serviceWorker.register('sw.js').catch(function () {}); });
  }

  // ---------- muezzin recordings ----------
  var FILES = { raad: 'adhan_raad', raad2: 'adhan_raad2', shakoor: 'adhan_shakoor', makkah: 'adhan_makkah', makkah_short: 'adhan_makkah_short', mulla: 'adhan_mulla', mulla_short: 'adhan_mulla_short', madinah: 'adhan_madinah',
    madinah_short: 'adhan_madinah_short', v1: 'adhan', fakhri: 'adhan_fakhri' };
  function fileFor(id, key) {
    if (key === 'fajr' && id === 'makkah') return 'adhan_makkah_fajr';
    if (key === 'fajr' && id === 'mulla') return 'adhan_mulla_fajr';
    return FILES[id] || FILES.raad;
  }
  var audio = new Audio(), nowKey = null, unlocked = false;
  audio.preload = 'none';
  // iPhone only lets a page play sound it was allowed to play once from a tap; do that on the first tap
  var SILENT = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=';
  function unlock() {
    if (unlocked) return; unlocked = true;
    if (!audio.src || audio.paused) {
      audio.src = SILENT;
      var pr = audio.play(); if (pr && pr.catch) pr.catch(function () {});
    }
  }
  document.addEventListener('touchend', unlock, { capture: true, once: true });
  document.addEventListener('click', unlock, { capture: true, once: true });

  P.webAudio = {
    /** Plays a voice; key is the prayer (null for a preview). */
    play: function (id, key) {
      if (key && P.rec) P.rec.pause(); // the adhan is not read over the Quran
      nowKey = key || null;
      audio.src = 'audio/' + fileFor(id, key) + '.m4a';
      var pr = audio.play();
      if (pr && pr.catch) pr.catch(function () { if (key) P.toast('بانگا ' + nameOf(key) + ' – ل ▶ بدە', 6000); });
      paintBar();
    },
    stop: function () { audio.pause(); try { audio.currentTime = 0; } catch (e) {} nowKey = null; paintBar(); },
    playing: function () { return !audio.paused && !audio.ended && audio.src.indexOf('audio/') > -1; }
  };
  function nameOf(k) { var p = P.PRAYERS.filter(function (x) { return x.key === k; })[0]; return p ? p.name : ''; }

  // a bar on every screen while it plays, with "stop"
  var bar = document.createElement('div');
  bar.className = 'adhan-bar'; bar.hidden = true; bar.setAttribute('role', 'status');
  bar.innerHTML = P.icon('mosque') + '<span class="spacer"></span><button class="btn" type="button">' + P.icon('close') + 'راوەستاندن</button>';
  document.body.appendChild(bar);
  bar.querySelector('button').addEventListener('click', function () { P.webAudio.stop(); });
  function paintBar() {
    var on = P.webAudio.playing();
    bar.hidden = !on;
    bar.querySelector('span').textContent = nowKey ? 'بانگا ' + nameOf(nowKey) : 'بانگ دهێتە خواندن';
    if (P.onNative) P.onNative();
  }
  ['playing', 'pause', 'ended', 'error'].forEach(function (e) { audio.addEventListener(e, paintBar); });

  // ---------- the adhan at prayer time, while Pawan is open ----------
  var last = P.load('webAdhanLast', 0);
  function tick() {
    var now = Date.now(), s = P.settings, t = P.todayTimes(new Date());
    ['fajr', 'dhuhr', 'asr', 'maghrib', 'isha'].forEach(function (k) {
      var at = t[k].getTime();
      if (at > last && at <= now && now - at < 90000) {
        last = at; P.save('webAdhanLast', at);
        var mode = (s.adhan && s.adhan[k]) || 'adhan';
        if (mode === 'off') return;
        if (mode === 'adhan') P.webAudio.play(s.voice, k);
        else P.toast('دەمێ نڤێژا ' + nameOf(k) + ' هات', 8000);
      }
    });
  }
  setInterval(tick, 5000);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) tick(); });

  // ---------- "add to home screen" card on the home screen ----------
  P.installHint = function (box) {
    if (!box || standalone || P.load('installHidden', false)) return;
    if (iOS) {
      box.innerHTML = '<div class="card install">' +
        '<button class="icon-btn x" data-x aria-label="داخستن">' + P.icon('close') + '</button>' +
        '<b>پاوانێ وەک ئەپەکێ ل سەر ئایفۆنا خۆ دانە</b>' +
        '<ol><li>ل خوارێ ل دوگمەیا <span class="ios-share">' + P.icon('share-ios') + '</span> (Share) بدە.</li>' +
        '<li><b>Add to Home Screen</b> هەلبژێرە.</li>' +
        '<li>ل <b>Add</b> بدە. ئایکۆنا پاوانێ ل سەر شاشێ دیار دبیت.</li></ol>' +
        '<p class="muted">ئەڤە ب تنێ د Safari دا دبیت.</p></div>';
    } else if (android) {
      box.innerHTML = '<div class="card install">' +
        '<button class="icon-btn x" data-x aria-label="داخستن">' + P.icon('close') + '</button>' +
        '<b>ئەپا پاوانێ بۆ ئەندرۆیدێ</b>' +
        '<p>ئەپا ئەندرۆیدێ بانگێ ب خۆ ل دەمێ نڤێژێ دخوینیت، تەنانەت دەمێ مۆبایل گرتی بیت.</p>' +
        '<a class="btn btn-primary" href="../download/pawan.apk" download>' + P.icon('download') + 'دابەزاندنا ئەپێ</a></div>';
    } else {
      return;
    }
    var x = box.querySelector('[data-x]');
    if (x) x.addEventListener('click', function () { P.save('installHidden', true); box.innerHTML = ''; });
  };
})();
