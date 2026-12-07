/* Router, tabs and the Android back button. */
(function () {
  'use strict';
  var P = window.Pawan, $ = P.$, $$ = P.$$;
  var view = $('#view'), cleanup = null, current = null, depth = 0;

  var TAB_OF = { home: 'home', quran: 'quran', surah: 'quran', search: 'quran', prayer: 'prayer', qibla: 'qibla',
    downloads: 'quran', more: 'more', tasbih: 'more', azkar: 'more', names: 'more', calendar: 'more', month: 'more' };

  function parse() {
    var h = location.hash.replace(/^#\/?/, ''), q = {}, parts = h.split('?');
    (parts[1] || '').split('&').forEach(function (kv) {
      if (!kv) return; var i = kv.indexOf('=');
      q[decodeURIComponent(i < 0 ? kv : kv.slice(0, i))] = i < 0 ? '' : decodeURIComponent(kv.slice(i + 1));
    });
    var seg = parts[0].split('/');
    var name = seg[0] || 'home';
    if (name === 'surah') q.n = seg[1]; else if (seg[1]) q.id = seg[1];
    if (!P.views[name]) name = 'home';
    return { name: name, params: q };
  }

  function render(extra) {
    P.closeSheet();
    if (cleanup) { try { cleanup(); } catch (e) {} cleanup = null; }
    var r = parse();
    if (extra) Object.keys(extra).forEach(function (k) { r.params[k] = extra[k]; });
    current = r;
    $$('#tabs a').forEach(function (a) { a.classList.toggle('active', a.dataset.tab === TAB_OF[r.name]); });
    if (r.name !== 'surah') window.scrollTo(0, 0);
    cleanup = P.views[r.name](view, r.params) || null;
    P.syncSystemColors();
  }
  P.rerender = function (extra) { render(extra); };

  // ---------- going from one screen to another: the new one slides in (from the left going on, as the app reads
  // right to left; from the right coming back), a tab fades in; with the View Transitions API the old one goes too
  var ROOTS = { home: 1, quran: 1, prayer: 1, qibla: 1, more: 1 }, goingBack = false;
  var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
  function navigate() {
    var from = current, to = parse(), back = goingBack;
    goingBack = false;
    var how = !from ? '' : back ? 'back' : ROOTS[to.name] && (ROOTS[from.name] || TAB_OF[to.name] !== TAB_OF[from.name]) ? 'tab' : 'fwd';
    if (!how || (still && still.matches)) { render(); return; }
    var root = document.documentElement;
    if (document.startViewTransition && !document.hidden) {
      root.dataset.nav = how;
      var t = document.startViewTransition(function () { render(); });
      var done = function () { if (root.dataset.nav === how) delete root.dataset.nav; };
      t.finished.then(done, done);
      return;
    }
    render();
    view.classList.remove('nav-fwd', 'nav-back', 'nav-tab');
    void view.offsetWidth;
    view.classList.add('nav-' + how);
  }
  view.addEventListener('animationend', function (e) {
    if (e.target === view) view.classList.remove('nav-fwd', 'nav-back', 'nav-tab');
  });

  window.addEventListener('hashchange', function () { depth++; navigate(); });
  P.goBack = function () {
    goingBack = true;
    if (depth > 0) { depth -= 2; history.back(); } else { location.hash = '#/home'; }
  };

  // Called by the Android app for the system back button. 1 = handled, 0 = let the app close.
  window.PawanBack = function () {
    if (P.closeSheet()) return 1;
    if (current && current.name !== 'home') { P.goBack(); return 1; }
    return 0;
  };

  $('#sheetBackdrop').addEventListener('click', P.closeSheet);
  P.sheetDrag();
  if (window.matchMedia) {
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    if (mq.addEventListener) mq.addEventListener('change', P.syncSystemColors);
  }
  P.applyTheme();
  P.applySizes();
  render();

  // opening animation: plays once per start, tap to skip
  var splash = $('#splash');
  if (splash) {
    var gone = false;
    var hide = function () {
      if (gone) return; gone = true;
      splash.classList.add('out');
      setTimeout(function () { splash.remove(); P.syncSystemColors(); }, 600);
    };
    splash.addEventListener('click', hide);
    setTimeout(hide, 2500);
  }

  // while an adhan plays: a bar on every screen to stop it (works even with notifications off)
  if (P.hasNative() && window.PawanNative.adhanPlaying) {
    var abar = document.createElement('div');
    abar.className = 'adhan-bar'; abar.hidden = true; abar.setAttribute('role', 'status');
    abar.innerHTML = P.icon('mosque') + '<span class="spacer">بانگ دهێتە خواندن</span>' +
      '<button class="btn" type="button">' + P.icon('close') + 'راوەستاندن</button>';
    document.body.appendChild(abar);
    abar.querySelector('button').addEventListener('click', function () { window.PawanNative.stopAdhan(); abar.hidden = true; });
    var checkBar = function () { try { abar.hidden = !window.PawanNative.adhanPlaying(); } catch (e) {} };
    setInterval(function () { if (!document.hidden) checkBar(); }, 1500);
    document.addEventListener('visibilitychange', checkBar);
    checkBar();
  }

  // the Hijri date under the lock-screen clock: the app keeps the day setting for its nightly update
  P.syncHijriLock();

  // adhan: hand the settings to the Android app and ask once for notification permission
  var st = P.syncAdhan();
  if (st && !st.notify && !P.load('askedNotify', false)) {
    P.save('askedNotify', true);
    setTimeout(function () { try { window.PawanNative.requestNotifications(); } catch (e) {} }, 1200);
  }
})();
