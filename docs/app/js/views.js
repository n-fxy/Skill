/* Screens. Each view renders into `el` and may return a cleanup function. */
(function () {
  'use strict';
  var P = window.Pawan, Q = P.Q, $ = P.$, $$ = P.$$, esc = P.esc, icon = P.icon, kn = P.kn;
  var V = P.views = {};

  function bar(title, opts) {
    opts = opts || {};
    return '<header class="bar">' +
      (opts.back ? '<button class="icon-btn" data-back aria-label="پاش">' + icon('back') + '</button>' : '<span style="width:8px"></span>') +
      '<h1>' + title + '</h1>' + (opts.actions || '') + '</header>';
  }
  function bindBack(el) {
    $$('[data-back]', el).forEach(function (b) { b.addEventListener('click', function () { P.goBack(); }); });
  }

  // ---------- the home header's scene: the mosque of the adhan screen, under the sky of the hour ----------
  var FAR = '<path d="M-40 300V228h30v-14c0-10 14-18 14-18s14 8 14 18v14h22v-30h8v-26l4-8 4 8v26h8v30h26v-10c0-12 18-20 18-20s18 8 18 20v10h18V300z"/>' +
    '<path d="M262 300v-62h18v-12c0-11 16-19 16-19s16 8 16 19v12h20v-36h6v-30l5-9 5 9v30h6v36h24v-8c0-9 13-15 13-15s13 6 13 15v8h20V300z"/>';
  var MOSQUE = '<svg class="hs-mosque" viewBox="-31 30 462 270" preserveAspectRatio="xMidYMax meet">' +
    '<defs><radialGradient id="hsHalo"><stop offset="0" stop-color="#ffd98a" stop-opacity=".5"/><stop offset="1" stop-color="#ffd98a" stop-opacity="0"/></radialGradient></defs>' +
    '<g class="hs-far">' + [-1200, -900, -600, -300, 0, 300, 600, 900, 1200].map(function (x) { return '<g transform="translate(' + x + ')">' + FAR + '</g>'; }).join('') + '</g>' +
    '<circle class="hs-ring" cx="74" cy="104" r="6"/><circle class="hs-ring d1" cx="74" cy="104" r="6"/><circle class="hs-ring d2" cx="74" cy="104" r="6"/>' +
    '<circle class="hs-ring d1" cx="326" cy="104" r="6"/><circle class="hs-ring d2" cx="326" cy="104" r="6"/><circle class="hs-ring" cx="326" cy="104" r="6"/>' +
    '<ellipse class="hs-halo" cx="200" cy="150" rx="150" ry="90" fill="url(#hsHalo)"/>' +
    '<g class="hs-near"><path d="M66 300V120h-5v-8h26v8h-5V300zM67 112V84c0-6 7-10 7-10s7 4 7 10v28zM69 76l5-30 5 30zM64 182h20v7H64z"/>' +
    '<path d="M318 300V120h-5v-8h26v8h-5V300zM319 112V84c0-6 7-10 7-10s7 4 7 10v28zM321 76l5-30 5 30zM316 182h20v7h-20z"/>' +
    '<path d="M86 300V212h28v88zM86 212c0-10 14-18 14-18s14 8 14 18zM286 300V212h28v88zM286 212c0-10 14-18 14-18s14 8 14 18z"/>' +
    '<path d="M110 300V176h180v124zM118 178c0-46 40-70 82-96 42 26 82 50 82 96zM124 178h152v-6H124zM198.5 82V60h3v22z"/>' +
    '<rect x="-3000" y="296" width="6400" height="40"/></g>' +
    '<path class="hs-gold" d="M203.2 44.5a8 8 0 1 0 0 13 6.3 6.3 0 1 1 0-13zM77 34a5 5 0 1 0 0 8 3.9 3.9 0 1 1 0-8zM329 34a5 5 0 1 0 0 8 3.9 3.9 0 1 1 0-8z"/>' +
    '<g class="hs-win"><path d="M132 252v-22a9 9 0 0 1 18 0v22z"/><path class="b" d="M160 252v-22a9 9 0 0 1 18 0v22z"/>' +
    '<path class="c" d="M222 252v-22a9 9 0 0 1 18 0v22z"/><path d="M250 252v-22a9 9 0 0 1 18 0v22z"/>' +
    '<path class="b" d="M186 300v-50a14 14 0 0 1 28 0v50z"/><path class="c" d="M94 262v-14a6 6 0 0 1 12 0v14z"/><path d="M294 262v-14a6 6 0 0 1 12 0v14z"/>' +
    '<path class="b" d="M70.5 160v-14a3.5 3.5 0 0 1 7 0v14zM322.5 160v-14a3.5 3.5 0 0 1 7 0v14z"/><path class="c" d="M192 156v-14a8 8 0 0 1 16 0v14z"/></g></svg>';

  function heroScene() {
    var stars = '', R = Math.random;
    for (var i = 0; i < 46; i++) {
      var z = R() < .15 ? 2.6 : R() < .5 ? 1.8 : 1.2;
      var up = R() < .6, x = up ? 18 + R() * 46 : R() < .5 ? R() * 28 : 72 + R() * 28, y = up ? R() * 17 : 73 + R() * 13;
      stars += '<i style="left:' + x.toFixed(1) + '%;top:' + y.toFixed(1) + '%;width:' + z + 'px;height:' + z +
        'px;animation-delay:' + (-R() * 4).toFixed(2) + 's;animation-duration:' + (2.5 + R() * 3).toFixed(2) + 's"></i>';
    }
    return '<div class="hero-sky" aria-hidden="true"><div class="hs-glow"></div><div class="hs-stars">' + stars + '</div>' +
      '<div class="hs-sun"></div><svg class="hs-moon" viewBox="-12 -12 24 24"><circle r="10"/><path/></svg>' + MOSQUE + '</div>';
  }
  /** The moon as it is on this day of the Hijri month: the lit part, right of the line while it waxes, left as it wanes. */
  function moonPath(day) {
    var p = ((day - .5) / 29.53) % 1, k = Math.cos(2 * Math.PI * p), wax = p < .5, rx = (10 * Math.abs(k)).toFixed(2);
    return 'M0 -10A10 10 0 0 ' + (wax ? 1 : 0) + ' 0 10A' + rx + ' 10 0 0 ' + (wax === (k > 0) ? 0 : 1) + ' 0 -10z';
  }
  function heroSky(sky, now) {
    var t = P.todayTimes(now), look = now < t.fajr || now >= t.isha ? 'night' : now < t.sunrise ? 'fajr' :
      now < t.asr ? 'day' : now < t.maghrib ? 'asr' : 'maghrib';
    // circles going out from the minarets for ten minutes from each adhan
    var calling = ['fajr', 'dhuhr', 'asr', 'maghrib', 'isha'].some(function (k) { return now - t[k] >= 0 && now - t[k] < 600000; });
    sky.setAttribute('class', 'hero-sky ' + look + (calling ? ' calling' : ''));
    var day = 0;
    try {
      new Intl.DateTimeFormat('en-u-ca-islamic-umalqura', { day: 'numeric' }).formatToParts(P.hijriDay(now))
        .forEach(function (x) { if (x.type === 'day') day = parseInt(x.value, 10); });
    } catch (e) { /* no Hijri calendar: no moon */ }
    var moon = $('.hs-moon', sky);
    moon.style.display = day > 1 && day < 29 ? '' : 'none'; // no moon to see at the month's turn
    if (day) $('path', moon).setAttribute('d', moonPath(day));
  }

  // =====================================================================
  // HOME
  // =====================================================================
  V.home = function (el) {
    var s = P.settings;
    el.innerHTML =
      '<section class="hero">' + heroScene() +
        '<div class="hero-top"><div class="hero-brand">پاوان<small>PAWAN</small></div><span class="spacer"></span>' +
        '<a class="icon-btn" href="#/settings" aria-label="رێکخستن">' + icon('gear') + '</a></div>' +
        '<div class="hero-dates"><div class="hijri" id="hHijri"></div><div id="hGreg"></div></div>' +
        '<a class="next" href="#/prayer"><div class="lbl">بانگا بێت</div><div class="time" id="hTime"></div>' +
        '<div class="name" id="hName"></div><div class="left" id="hLeft"></div></a>' +
        '<div class="mini-times" id="hMini"></div>' +
      '</section>' +
      '<div class="wrap"><div id="hInstall"></div><div id="hWarn"></div><div id="hContinue"></div><div id="hEvent"></div><div id="hDaily"></div>' +
        '<div class="tiles">' +
          '<a class="tile" href="#/azkar">' + icon('hands') + 'زکر</a>' +
          '<a class="tile" href="#/tasbih">' + icon('beads') + 'تەسبیح</a>' +
          '<a class="tile" href="#/names">' + icon('star') + 'ناڤێن خودێ</a>' +
          '<a class="tile" href="#/calendar">' + icon('calendar') + 'رۆژێن پیرۆز</a>' +
        '</div>' +
      '</div>';

    function tick() {
      var now = new Date(), nx = P.nextPrayer(now);
      heroSky($('.hero-sky', el), now);
      $('#hHijri', el).textContent = P.hijri(now);
      $('#hGreg', el).textContent = P.gregorian(now) + ' – ' + s.place;
      $('#hName', el).textContent = nx.p.name;
      $('#hTime', el).textContent = P.fmtTime(nx.at);
      $('#hLeft', el).textContent = P.fmtLeft(nx.at - now);
      $('#hMini', el).innerHTML = P.PRAYERS.map(function (p) {
        return '<div class="' + (p.key === nx.p.key ? 'on' : '') + '">' +
          p.name + '<b>' + P.fmtTime(nx.times[p.key]) + '</b></div>';
      }).join('');
    }
    tick();
    var timer = setInterval(tick, 20000);
    if (P.installHint) P.installHint($('#hInstall', el));
    // something on the phone may stop the adhan: point to the fix
    if (P.adhanProblems && P.adhanProblems(P.adhanStatus())) {
      $('#hWarn', el).innerHTML = '<a class="card event warn" href="#/prayer?fix=1">' + icon('mosque') +
        '<div class="spacer"><b>بانگ دبیت ل سەر ڤێ مۆبایلێ نەهێت</b><div class="muted">رێکخستنەکا مۆبایلێ رێگرە، ب دوو خولەکان چاک دبیت</div></div>' +
        '<span class="days">چاککرن</span></a>';
    }
    var nextEv = P.upcomingEvents ? P.upcomingEvents(new Date(), 400)[0] : null;
    if (nextEv) $('#hEvent', el).innerHTML = '<a class="card event" href="#/calendar">' + icon('calendar') +
      '<div class="spacer"><b>' + esc(nextEv.name) + '</b><div class="muted">' + (nextEv.night ? 'ئێڤارا ' : '') + esc(P.gregorian(nextEv.date)) + '</div></div>' +
      '<span class="days">' + (nextEv.days === 0 ? 'ئەڤرۆ' : nextEv.days === 1 ? 'سوبەهی' : 'پشتی ' + kn(nextEv.days) + ' رۆژان') + '</span></a>';

    Q.loadIndex().then(function () {
      var lr = Q.lastRead();
      if (lr) {
        var info = Q.info(lr.s);
        $('#hContinue', el).innerHTML =
          '<a class="card continue" href="#/surah/' + lr.s + '?a=' + lr.a + '">' +
          '<span class="badge-star">' + icon('star') + '<b>' + kn(lr.s) + '</b></span>' +
          '<div class="spacer"><div class="muted" style="font:500 13.5px var(--f-ui)">بەردەوامبوون ل خواندنێ</div>' +
          '<div class="ar">' + esc(Q.show(Q.name(info.n))) + '</div></div>' +
          '<div style="font:600 15px var(--f-ui);color:var(--gold-ink)">ئایەتا ' + kn(lr.a) + '</div></a>';
      }
      var ref = Q.daily();
      return Q.surah(ref[0]).then(function (d) {
        $('#hDaily', el).innerHTML =
          '<a class="card ayah-day" href="#/surah/' + ref[0] + '?a=' + ref[1] + '">' +
          '<h2>' + icon('star') + 'ئایەتا ئەڤرۆ</h2>' +
          '<div class="ar">' + Q.html(d.a[ref[1] - 1]) + '</div>' +
          (P.settings.trans === 'none' ? '' : '<p class="tr">' + esc(Q.trText(d, ref[1])) + '</p>') +
          '<div class="ref">' + esc(Q.plainName(ref[0])) + ' – ' + kn(ref[1]) + '</div></a>';
      });
    });
    return function () { clearInterval(timer); };
  };

  // =====================================================================
  // QURAN: surah list / juz / bookmarks
  // =====================================================================
  V.quran = function (el, params) {
    var tab = params.tab === 'juz' ? 'juz' : params.tab === 'bm' ? 'bm' : 'sura';
    el.innerHTML = bar('قورئانا پیرۆز', { actions: P.dl && P.dl.supported ?
        '<a class="icon-btn" href="#/downloads" aria-label="دابەزاندنا قورئانێ بۆ بێ ئینتەرنێت">' + icon('download') + '</a>' : '' }) +
      '<div class="wrap">' +
        '<label class="field">' + icon('search') + '<input id="qf" type="search" placeholder="ناڤ یان ژمارا سوورەتێ، یان پەیڤەک ژ ئایەتان…" enterkeyhint="search"></label>' +
        '<button class="btn btn-primary" id="qft" hidden>' + icon('search') + '<span></span></button>' +
        '<div class="seg" id="qtabs"><button data-t="sura">سوورەت</button><button data-t="juz">جوزئ</button><button data-t="bm">نیشانکری</button></div>' +
        '<div class="list" id="ql"></div>' +
      '</div>';
    var input = $('#qf', el), list = $('#ql', el), ftBtn = $('#qft', el);

    function setTab(t) {
      tab = t;
      $$('#qtabs button', el).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.t === t); });
      history.replaceState(null, '', '#/quran' + (t === 'sura' ? '' : '?tab=' + t));
      render();
    }
    function surahRow(s) {
      return '<a class="item" href="#/surah/' + s.n + '">' +
        '<span class="badge-star">' + icon('star') + '<b>' + kn(s.n) + '</b></span>' +
        '<div class="main"><div class="ar">' + esc(Q.show(Q.name(s.n))) + '</div>' +
        '<div class="sub">' + Q.typeName(s.t) + ' – ' + kn(s.c) + ' ئایەت</div></div></a>';
    }
    function render() {
      var q = input.value.trim();
      ftBtn.hidden = q.length < 2;
      $('span', ftBtn).textContent = 'لێگەریان د ئایەتان دا: «' + q + '»';
      if (tab === 'sura') {
        var nq = P.norm(q), num = parseInt(q.replace(/[٠-٩]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'.indexOf(d); }), 10);
        var rows = Q.index.surahs.filter(function (s) {
          if (!q) return true;
          if (num && s.n === num) return true;
          return P.norm(s.ar).indexOf(nq) > -1 || s.en.toLowerCase().indexOf(q.toLowerCase()) > -1;
        });
        list.innerHTML = rows.length ? rows.map(surahRow).join('') : '<div class="empty">چ سوورەت نەهاتنە دیتن</div>';
      } else if (tab === 'juz') {
        list.innerHTML = Q.index.juz.map(function (j, i) {
          return '<a class="item" href="#/surah/' + j[0] + '?a=' + j[1] + '">' +
            '<span class="badge-star">' + icon('star') + '<b>' + kn(i + 1) + '</b></span>' +
            '<div class="main"><div class="title">جوزئا ' + kn(i + 1) + '</div>' +
            '<div class="sub">' + esc(Q.plainName(j[0])) + ' – ئایەتا ' + kn(j[1]) + '</div></div></a>';
        }).join('');
      } else {
        var bms = Q.bookmarks();
        if (!bms.length) { list.innerHTML = '<div class="empty">هێشتا چ ئایەت نەهاتینە نیشانکرن.<br>ل سەر ئایەتەکێ بدە و «نیشانکرن» هەلبژێرە.</div>'; return; }
        list.innerHTML = bms.map(function (b, i) {
          return '<a class="item" href="#/surah/' + b.s + '?a=' + b.a + '">' +
            '<span class="badge-star">' + icon('bookmark-f') + '</span>' +
            '<div class="main"><div class="title">' + esc(Q.plainName(b.s)) + ' – ئایەتا ' + kn(b.a) + '</div>' +
            '<div class="snip ar" style="font-size:20px" id="bm' + i + '"></div></div></a>';
        }).join('');
        bms.forEach(function (b, i) {
          Q.surah(b.s).then(function (d) {
            var t = d.a[b.a - 1], node = $('#bm' + i, el);
            if (node) node.textContent = Q.show(t.length > 70 ? t.slice(0, 70) + '…' : t);
          });
        });
      }
    }
    Q.loadIndex().then(function () { setTab(tab); });
    $('#qtabs', el).addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) setTab(b.dataset.t); });
    input.addEventListener('input', function () { if (tab !== 'sura' && input.value.trim()) setTab('sura'); else render(); });
    input.addEventListener('keydown', function (e) { if (e.key === 'Enter' && input.value.trim().length >= 2) goSearch(); });
    ftBtn.addEventListener('click', goSearch);
    function goSearch() { location.hash = '#/search?q=' + encodeURIComponent(input.value.trim()); }
  };

  // =====================================================================
  // SURAH READER: the pages of the Madinah mushaf (15 lines, data/mushaf.json), the tafsir of the page under it
  // =====================================================================
  var BASMALA = 'بِسۡمِ ٱللَّهِ ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ';
  V.surah = function (el, params) {
    var n = Math.min(114, Math.max(1, parseInt(params.n, 10) || 1)), target = parseInt(params.a, 10) || 0;
    document.body.classList.add('reading');
    el.innerHTML = bar('', { back: true, actions: '<button class="icon-btn" id="rPlay" aria-label="گوهداری">' + icon('listen') + '</button>' +
      '<button class="icon-btn" id="rAa" aria-label="تەفسیر">' + icon('text') + '</button>' }) +
      '<div id="rBody"><div class="empty">…</div></div>';
    var body = $('#rBody', el), cur = 0, first = null, marked = '', lastTouch = 0, ready = false, unRec = null, gen = 0, rec = P.recState;

    Promise.all([Q.loadIndex(), Q.mushaf()]).then(function () { show(Q.pageOf(n, target || 1), target); });

    /** Page p, its words one by one (each knows its ayah, "s:a"), and the tafsir of the ayahs that end on it. */
    function show(p, flashA, turn) {
      var lines = Q.M.pages[p - 1], my = ++gen, surahs = [];
      lines.forEach(function (l) {
        if (l.h) surahs.push(l.h);
        else if (l.length) l.forEach(function (g) { if (surahs.indexOf(g[0]) < 0) surahs.push(g[0]); });
      });
      Promise.all(surahs.map(function (s) { return Q.surah(s); })).then(function () {
        if (my !== gen) return;
        cur = p; first = null;
        var ends = [], html = '';
        lines.forEach(function (l) {
          if (l.h) { html += '<div class="ml m-sura"><span>سُورَةُ ' + esc(Q.show(Q.info(l.h).ar)) + '</span></div>'; return; }
          if (l.b) { html += '<div class="ml m-basmala">' + BASMALA + '</div>'; return; }
          html += '<div class="ml t">' + l.map(function (g) {
            var k = g[0] + ':' + g[1], words = g[2].split(' '), last = words[words.length - 1];
            if (!first) first = { s: g[0], a: g[1] };
            var end = /^[\u0660-\u0669]+$/.test(last);
            if (end) { words.pop(); ends.push(g); }
            return words.map(function (w) { return '<span class="w" data-k="' + k + '">' + w + '</span>'; }).join('') +
              (end ? '<span class="w end' + (Q.isBookmarked(g[0], g[1]) ? ' bm' : '') + '" data-k="' + k + '">' + last + '</span>' : '');
          }).join('') + '</div>';
        });
        var juz = 0;
        Q.index.juz.forEach(function (j, i) { if (j[0] < first.s || (j[0] === first.s && j[1] <= first.a)) juz = i + 1; });
        // the page's label names the surah it starts in, as the print; the bar the surah opened, until a page is turned
        var own = !turn && surahs.indexOf(n) > -1, name = esc(Q.show(Q.name(first.s)));
        var nav = '<div class="reader-nav">' +
          (p > 1 ? '<button class="btn" data-go="-1">' + icon('prev') + 'رووپەلێ بەری</button>' : '') +
          (p < 604 ? '<button class="btn btn-primary" data-go="1">رووپەلێ پشتی' + icon('next') + '</button>' : '') + '</div>';
        $('.bar h1', el).innerHTML = '<span class="ar">' + (own ? esc(Q.show(Q.name(n))) : name) + '</span>';
        body.innerHTML = '<div class="mushaf"><div class="m-head"><span class="ar">' + name + '</span><span>جوزئا ' + kn(juz) + '</span></div>' +
          '<div class="m-page' + (p < 3 ? ' m-open' : '') + '">' + html + '</div><div class="m-num">' + kn(p) + '</div></div>' +
          nav + (P.settings.trans === 'none' ? '' : tafsirOf(ends, surahs.length > 1) + nav); // again under a long tafsir
        fit();
        if (turn) {
          body.classList.remove('turn-next', 'turn-prev'); void body.offsetWidth; body.classList.add('turn-' + turn);
          history.replaceState(history.state, '', '#/surah/' + first.s + '?a=' + first.a); // a reload opens this page
        }
        window.scrollTo(0, 0);
        if (flashA) $$('.w[data-k="' + n + ':' + flashA + '"]', body)
          .forEach(function (x) { x.classList.add('flash'); });
        if (own) Q.setLastRead(n, flashA || (n === first.s ? first.a : 1)); else Q.setLastRead(first.s, first.a);
        ready = true; marked = '';
        followRec(rec);
      });
    }
    // an explanation of several ayahs comes after the last of them, on the page that ayah ends on
    function tafsirOf(ends, many) {
      var out = '';
      ends.forEach(function (g) {
        var s = g[0], a = g[1], d = Q.cache[s], r = Q.group(d, a);
        if (a === 1 && d.i4) out += '<div class="tr-intro"><b>سوورەتا ' + esc(Q.plainName(s)) + ':</b> ' + esc(d.i4) + '</div>';
        if (a !== r[1]) return;
        out += '<div class="tr"><span class="tr-range">' + (many ? esc(Q.plainName(s)) + ' ' : r[0] < r[1] ? 'ئایەتێن ' : 'ئایەتا ') +
          (r[0] < r[1] ? kn(r[0]) + '–' + kn(r[1]) : kn(a)) + '</span>' + esc(d.t4[r[0] - 1]) + '</div>';
      });
      return out ? '<section class="m-tafsir"><h2>تەفسیرا ساناهی</h2>' + out + '</section>' : '';
    }
    /** One size for the page, so its widest line fills the width; the others are stretched to it (kashida, then
        the spaces), a short one is centred. */
    function fit() {
      var pg = $('.m-page', body); if (!pg) return;
      $$('.w[data-t]', pg).forEach(function (w) { w.textContent = w.dataset.t; w.removeAttribute('data-t'); });
      var lines = $$('.ml.t', pg), ref = 20, open = pg.classList.contains('m-open');
      pg.style.fontSize = ref + 'px'; pg.classList.add('m-measure');
      var ws = lines.map(function (l) { return l.offsetWidth / ref; });
      pg.classList.remove('m-measure');
      var widest = Math.max.apply(null, ws.concat(17.5)); // pages 1-2 and short pages: no bigger than a full page's lines
      var fs = (pg.clientWidth / widest) * 0.99;
      pg.style.fontSize = fs + 'px';
      var m = document.createElement('span');
      m.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap';
      m.textContent = '\u0640'.repeat(20); pg.appendChild(m);
      var tw = m.offsetWidth / 20; m.remove();
      lines.forEach(function (l, i) {
        var short = open || ws[i] < widest * 0.72;
        l.classList.toggle('short', short);
        if (!short && tw) stretch(l, Math.floor((pg.clientWidth - ws[i] * fs) * 0.7 / tw));
      });
    }
    // k tatweels, spread over the words of the line (at most two in one word), each where Q.stretchAt puts it
    function stretch(l, k) {
      var words = $$('.w:not(.end)', l).map(function (w) { return { el: w, at: Q.stretchAt(w.textContent), n: 0 }; })
        .filter(function (x) { return x.at.length; });
      if (k < 1 || !words.length) return;
      for (var round = 0; k > 0 && round < 2; round++) {
        var r = Math.min(k, words.length);
        for (var t = 0; t < r; t++) words[Math.floor((t + 0.5) * words.length / r)].n++;
        k -= r;
      }
      words.forEach(function (x) {
        if (!x.n) return;
        var t = x.el.textContent, i = x.at[0];
        x.el.dataset.t = t; x.el.textContent = t.slice(0, i) + '\u0640'.repeat(x.n) + t.slice(i);
      });
      if (l.scrollWidth > l.clientWidth + 1) words.forEach(function (x) { // the font drew them wider than measured
        if (x.el.dataset.t) { x.el.textContent = x.el.dataset.t; x.el.removeAttribute('data-t'); }
      });
    }
    function go(step) {
      var p = cur + step;
      if (!ready || p < 1 || p > 604) return;
      show(p, 0, step > 0 ? 'next' : 'prev');
    }

    body.addEventListener('click', function (e) {
      var b = e.target.closest('[data-go]');
      if (b) { go(+b.dataset.go); return; }
      var w = e.target.closest('.w'); if (!w) return;
      var k = w.dataset.k.split(':'), s = +k[0], a = +k[1];
      ayahActions(s, a, Q.cache[s], function (on) {
        $$('.w.end[data-k="' + s + ':' + a + '"]', body).forEach(function (x) { x.classList.toggle('bm', on); });
      });
    });
    // a page is turned as in a mushaf: drawn to the right for the next one (it reads right to left)
    var sx = 0, sy = 0, st = 0;
    var down = function (e) { var t = e.touches[0]; sx = t.clientX; sy = t.clientY; st = Date.now(); lastTouch = st; };
    var up = function (e) {
      var t = e.changedTouches[0], dx = t.clientX - sx, dy = t.clientY - sy;
      if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy) && Date.now() - st < 800) go(dx > 0 ? 1 : -1);
    };
    body.addEventListener('touchstart', down, { passive: true });
    body.addEventListener('touchend', up, { passive: true });
    var touched = function () { lastTouch = Date.now(); };
    window.addEventListener('wheel', touched, { passive: true });
    window.addEventListener('resize', fit);

    bindBack(el);
    $('#rAa', el).addEventListener('click', function () { textSheet(); });

    // ---------- listening: the button, the ayah being read, and turning the page with it ----------
    $('#rPlay', el).addEventListener('click', function () {
      var s = P.recState;
      if (s.active && $('.w[data-k="' + s.surah + ':' + s.ayah + '"]', body)) { P.rec.toggle(); return; }
      var start = function () { if (first) P.rec.play(first.s, first.a); else P.rec.play(n, 1); };
      if (P.load('recPicked', false)) start(); else P.reciterSheet(start);
    });
    function followRec(s) {
      rec = s;
      var btn = $('#rPlay', el);
      if (btn) btn.innerHTML = icon(s.active && s.playing && $('.w[data-k="' + s.surah + ':' + s.ayah + '"]', body) ? 'pause' : 'listen');
      if (!ready) return;
      var k = s.active ? s.surah + ':' + s.ayah : '';
      if (k === marked) return;
      var was = marked && $('.w[data-k="' + marked + '"]', body);
      $$('.w.playing', body).forEach(function (x) { x.classList.remove('playing'); });
      marked = k;
      if (!k) return;
      var on = $$('.w[data-k="' + k + '"]', body);
      if (on.length) { on.forEach(function (x) { x.classList.add('playing'); }); return; }
      // the recitation went on past this page: follow it, unless the reader is busy here
      if (was && Date.now() - lastTouch > 5000) show(Q.pageOf(s.surah, s.ayah), 0, 'next');
    }
    unRec = P.onRec(followRec);

    function textSheet() {
      var s = P.settings;
      P.openSheet('<h3>تەفسیر</h3>' +
        '<div class="label">قەبارێ تەفسیرێ</div><input class="range" id="sTr" type="range" min="13" max="24" value="' + s.trSize + '">' +
        '<div class="label">تەفسیر ل ژێر رووپەلی</div><div class="seg" id="sTrans">' + TR_CHOICES + '</div>' +
        '<div class="seg-note" id="sTransNote"></div>',
        function (sh) {
          var mark = function (v) {
            $$('#sTrans button', sh).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.v === v); });
            $('#sTransNote', sh).innerHTML = trNote(v);
          };
          mark(s.trans);
          $('#sTr', sh).addEventListener('input', function (e) { P.setSetting('trSize', +e.target.value); });
          $('#sTrans', sh).addEventListener('click', function (e) {
            var b = e.target.closest('button'); if (!b || b.dataset.v === P.settings.trans) return;
            P.setSetting('trans', b.dataset.v);
            mark(b.dataset.v);
            // seen changing first, then the page with it
            setTimeout(function () { P.closeSheet(); if (first) P.rerender({ n: first.s, a: first.a }); }, 420);
          });
        });
    }

    return function () {
      document.body.classList.remove('reading');
      gen++;
      if (unRec) unRec();
      window.removeEventListener('wheel', touched);
      window.removeEventListener('resize', fit);
    };
  };

  var TR_CHOICES = '<button data-v="t4">تەفسیرا ساناهی</button><button data-v="none">بێ تەفسیر</button>';
  /** What the tafsir choice means, under it. */
  function trNote(v) {
    return v === 'none' ? 'ئایەت ب تنێ دیار دبن، <b>بێ تەفسیر</b>' : 'ل ژێر هەر رووپەلەکێ <b>تەفسیرا ساناهی</b> یا ئایەتێن وی دیار دبت';
  }

  function ayahText(n, a, d) {
    return d.a[a - 1] + ' ﴿' + kn(a) + '﴾' + (P.settings.trans === 'none' ? '' : '\n\n' + Q.trText(d, a)) +
      '\n\n(' + Q.plainName(n) + ' – ' + kn(a) + ')';
  }
  function tafsirSheet(n, a, d) {
    var g = Q.group(d, a);
    P.openSheet('<h3>تەفسیرا ساناهی – ' + esc(Q.plainName(n)) + ' ' +
      (g[0] < g[1] ? kn(g[0]) + '–' + kn(g[1]) : kn(a)) + '</h3>' +
      '<p class="tafsir">' + esc(Q.trText(d, a)) + '</p>' +
      '<p class="tafsir-by">' + esc(Q.TRANS.t4.by) + '</p>');
  }
  function ayahActions(n, a, d, onBm) {
    var marked = Q.isBookmarked(n, a);
    P.openSheet('<h3>' + esc(Q.plainName(n)) + ' – ئایەتا ' + kn(a) + '</h3><div class="acts">' +
      '<button class="act" data-x="listen">' + icon('listen') + 'گوهداری ژ ڤێرێ</button>' +
      '<button class="act" data-x="bm">' + icon(marked ? 'bookmark-f' : 'bookmark') + (marked ? 'لابرنا نیشانێ' : 'نیشانکرن') + '</button>' +
      '<button class="act" data-x="copy">' + icon('copy') + 'کۆپیکرن</button>' +
      '<button class="act" data-x="share">' + icon('share') + 'پارڤەکرن</button>' +
      '<button class="act" data-x="last">' + icon('quran') + 'ل ڤێرێ راوەستیام (جهێ خواندنێ)</button>' +
      (P.settings.trans === 'none' ? '<button class="act" data-x="tafsir">' + icon('text') + 'تەفسیرا ساناهی</button>' : '') +
      '</div>', function (sh) {
      sh.onclick = function (e) {
        var b = e.target.closest('[data-x]'); if (!b) return;
        var x = b.dataset.x;
        P.closeSheet();
        if (x === 'bm') {
          var on = Q.toggleBookmark(n, a);
          if (onBm) onBm(on);
          P.toast(on ? 'ئایەت هاتە نیشانکرن ✓' : 'نیشان هاتە لابرن');
        } else if (x === 'copy') {
          P.copy(ayahText(n, a, d));
        } else if (x === 'share') {
          P.share(ayahText(n, a, d));
        } else if (x === 'listen') {
          var go = function () { P.rec.play(n, a); };
          if (P.load('recPicked', false)) go(); else P.reciterSheet(go);
        } else if (x === 'last') {
          Q.setLastRead(n, a); P.toast('جهێ خواندنێ هاتە پاشەکەفتکرن ✓');
        } else if (x === 'tafsir') {
          tafsirSheet(n, a, d);
        }
      };
    });
  }

  // =====================================================================
  // SEARCH
  // =====================================================================
  V.search = function (el, params) {
    var q = params.q || '';
    document.body.classList.add('reading');
    el.innerHTML = bar('لێگەریان د قورئانێ دا', { back: true }) +
      '<div class="wrap"><label class="field">' + icon('search') + '<input id="sq" type="search" enterkeyhint="search"></label>' +
      '<div class="muted" id="sinfo" style="font:500 14px var(--f-ui)"></div><div class="list" id="sres" hidden></div></div>';
    bindBack(el);
    var input = $('#sq', el); input.value = q;
    function run() {
      var query = input.value.trim();
      if (query.length < 2) return;
      history.replaceState(null, '', '#/search?q=' + encodeURIComponent(query));
      $('#sinfo', el).textContent = 'لێگەریان… (جارا ئێکێ هندەک چرکەیان دڤێت)';
      Q.loadIndex().then(function () { return Q.search(query); }).then(function (r) {
        $('#sinfo', el).textContent = r.total ? kn(r.total) + ' ئایەت هاتنە دیتن' + (r.total > r.items.length ? ' (' + kn(r.items.length) + ' یێن ئێکێ ل ڤێرێ نە)' : '') : 'چ ئایەت نەهاتنە دیتن';
        var box = $('#sres', el); box.hidden = !r.items.length;
        box.innerHTML = r.items.map(function (it) {
          var d = Q.cache[it.s], ar = d.a[it.a - 1], tr = Q.trText(d, it.a);
          return '<a class="item" href="#/surah/' + it.s + '?a=' + it.a + '"><div class="main">' +
            '<div class="title" style="color:var(--gold-ink)">' + esc(Q.plainName(it.s)) + ' – ئایەتا ' + kn(it.a) + '</div>' +
            '<div class="ar" style="font-size:21px;line-height:1.9">' + Q.html(ar.length > 90 ? ar.slice(0, 90) + '…' : ar) + '</div>' +
            '<div class="snip">' + esc(tr.length > 170 ? tr.slice(0, 170) + '…' : tr) + '</div></div></a>';
        }).join('');
      });
    }
    input.addEventListener('keydown', function (e) { if (e.key === 'Enter') { input.blur(); run(); } });
    run();
    return function () { document.body.classList.remove('reading'); };
  };

  // =====================================================================
  // PRAYER TIMES
  // =====================================================================
  V.prayer = function (el, params) {
    var s = P.settings, day = new Date(), timer;
    el.innerHTML = bar('دەمێن بانگێ') +
      '<div class="wrap">' +
        '<div class="card"><div class="place">' + icon('pin') +
          '<div class="spacer"><div class="city" id="pCity"></div><div class="coords" id="pCoords"></div></div>' +
          '<button class="btn" id="pChange">گوهۆڕین</button></div>' +
          '<div class="daynav"><button class="icon-btn" id="pPrev" aria-label="رۆژا بەری">' + icon('prev') + '</button>' +
          '<div class="d" id="pDay"></div><button class="icon-btn" id="pNext" aria-label="رۆژا پشتی">' + icon('next') + '</button></div></div>' +
        '<div class="list times" id="pTimes"></div>' +
        '<div class="card" id="pAdhan"></div>' +
        '<div class="card"><h2>' + icon('gear') + 'رێکخستنێن حسابکرنێ</h2>' +
          '<div class="label">رێکا حسابکرنێ</div><select class="select" id="pMethod"></select>' +
          '<div class="label">نڤێژا ئێڤاری</div><div class="seg" id="pAsr"><button data-v="shafii">شافعی</button><button data-v="hanafi">حەنەفی</button></div>' +
          '<div class="label">دەمژمێر</div><div class="seg" id="pClock"><button data-v="12">١٢ دەمژمێری</button><button data-v="24">٢٤ دەمژمێری</button></div>' +
          '<div class="label">گوهۆڕینا دەمان ب خولەکان (دا وەک مزگەفتا تە لێ بهێت)</div><div class="adj" id="pAdj"></div>' +
        '</div>' +
      '</div>';

    var sel = $('#pMethod', el);
    sel.innerHTML = Object.keys(P.METHODS).map(function (k) { return '<option value="' + k + '">' + P.METHODS[k].name + '</option>'; }).join('');
    sel.value = s.method;
    sel.addEventListener('change', function () { P.setSetting('method', sel.value); render(); });
    function segBind(id, key, cast) {
      var box = $(id, el);
      var paint = function () { $$('button', box).forEach(function (b) { b.setAttribute('aria-pressed', String(cast(b.dataset.v)) === String(s[key])); }); };
      paint();
      box.addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; P.setSetting(key, cast(b.dataset.v)); paint(); render(); });
    }
    segBind('#pAsr', 'asr', String);
    segBind('#pClock', 'clock', Number);

    function renderAdj() {
      $('#pAdj', el).innerHTML = P.PRAYERS.map(function (p) {
        var v = s.adj[p.key] || 0;
        return '<span>' + p.name + '</span><button class="icon-btn" data-k="' + p.key + '" data-d="-1">−</button>' +
          '<b>' + (v > 0 ? '+' : '') + kn(v) + '</b><button class="icon-btn" data-k="' + p.key + '" data-d="1">+</button>';
      }).join('');
    }
    $('#pAdj', el).addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var adj = Object.assign({}, s.adj); adj[b.dataset.k] = Math.max(-30, Math.min(30, (adj[b.dataset.k] || 0) + (+b.dataset.d)));
      P.setSetting('adj', adj); renderAdj(); render();
    });

    function render() {
      var now = new Date(), isToday = day.toDateString() === now.toDateString();
      $('#pCity', el).textContent = s.place;
      $('#pCoords', el).textContent = s.lat.toFixed(3) + ', ' + s.lng.toFixed(3);
      $('#pDay', el).innerHTML = esc(P.gregorian(day)) + '<small>' + esc(P.hijri(day)) + (isToday ? '' : ' – <a href="#" id="pToday">ئەڤرۆ</a>') + '</small>';
      var t = P.prayerTimes(day, s.lat, s.lng, s.method, s.asr, s.adj);
      var nx = isToday ? P.nextPrayer(now) : null;
      $('#pTimes', el).innerHTML = P.PRAYERS.map(function (p) {
        var cls = isToday && nx && nx.p.key === p.key && nx.at.getDate() === now.getDate() ? 'on' : (isToday && t[p.key] < now ? 'past' : '');
        return '<div class="t ' + cls + '">' + icon(p.icon) + '<span class="n">' + p.name + '</span><span class="v">' + P.fmtTime(t[p.key]) + '</span></div>';
      }).join('');
      var today = $('#pToday', el);
      if (today) today.addEventListener('click', function (e) { e.preventDefault(); day = new Date(); render(); });
    }
    $('#pPrev', el).addEventListener('click', function () { day = new Date(day.getFullYear(), day.getMonth(), day.getDate() - 1); render(); });
    $('#pNext', el).addEventListener('click', function () { day = new Date(day.getFullYear(), day.getMonth(), day.getDate() + 1); render(); });
    $('#pChange', el).addEventListener('click', function () { P.citySheet(render); });
    renderAdj(); render();
    var stopAdhanCard = P.adhanCard($('#pAdhan', el));
    if (params && params.fix) setTimeout(function () { $('#pAdhan', el).scrollIntoView({ block: 'start' }); }, 50);
    timer = setInterval(render, 60000);
    return function () { clearInterval(timer); stopAdhanCard(); };
  };

  P.citySheet = function (done) {
    P.openSheet('<h3>باژێڕێ خۆ هەلبژێرە</h3>' +
      '<div class="acts" style="margin-bottom:10px"><button class="act" id="cGps">' + icon('gps') + 'جهێ من ب GPS</button></div>' +
      '<label class="field" style="box-shadow:none">' + icon('search') + '<input id="cQ" placeholder="لێگەریان…"></label>' +
      '<div class="list" id="cList" style="margin-top:10px;box-shadow:none"></div>', function (sh) {
      var paint = function () {
        var q = P.norm($('#cQ', sh).value.trim());
        $('#cList', sh).innerHTML = P.CITIES.filter(function (c) { return !q || P.norm(c[1]).indexOf(q) > -1 || c[0].indexOf(q) > -1; })
          .map(function (c) { return '<button class="item" style="width:100%;border-inline:0;border-top:0;background:none;font:600 16px var(--f-ui)" data-c="' + c[0] + '">' + icon('pin') + '<span class="main" style="text-align:start">' + c[1] + '</span>' + (P.settings.city === c[0] ? '✓' : '') + '</button>'; }).join('');
      };
      paint();
      $('#cQ', sh).addEventListener('input', paint);
      $('#cList', sh).addEventListener('click', function (e) {
        var b = e.target.closest('[data-c]'); if (!b) return;
        var c = P.CITIES.filter(function (x) { return x[0] === b.dataset.c; })[0];
        P.setSetting('city', c[0]); P.setSetting('place', c[1]); P.setSetting('lat', c[2]); P.setSetting('lng', c[3]);
        P.closeSheet(); if (done) done();
      });
      $('#cGps', sh).addEventListener('click', function () {
        if (!navigator.geolocation) { P.toast('GPS ل ڤێرێ نینە'); return; }
        P.toast('جهێ تە دهێتە دیتن…', 8000);
        navigator.geolocation.getCurrentPosition(function (pos) {
          P.setSetting('city', 'gps'); P.setSetting('place', 'جهێ من');
          P.setSetting('lat', pos.coords.latitude); P.setSetting('lng', pos.coords.longitude);
          P.toast('جهێ تە هاتە دیتن ✓'); P.closeSheet(); if (done) done();
        }, function () {
          P.toast('نەشیا جهێ تە بزانم. GPS ڤەکە و رێ بدە ئەپێ، یان باژێڕەکی هەلبژێرە.', 5000);
        }, { enableHighAccuracy: false, timeout: 15000, maximumAge: 600000 });
      });
    });
  };

  // =====================================================================
  // QIBLA
  // =====================================================================
  V.qibla = function (el) {
    var s = P.settings, bearing = P.qiblaBearing(s.lat, s.lng), km = P.distanceToKaaba(s.lat, s.lng);
    var ticks = '';
    for (var i = 0; i < 72; i++) {
      var long = i % 9 === 0;
      ticks += '<line x1="150" y1="' + (long ? 16 : 20) + '" x2="150" y2="28" stroke="currentColor" stroke-width="' + (long ? 2 : 1) + '" opacity="' + (long ? .8 : .35) + '" transform="rotate(' + (i * 5) + ' 150 150)"/>';
    }
    var label = function (txt, deg) {
      return '<text x="150" y="50" text-anchor="middle" font-family="Kufi" font-size="15" fill="currentColor" transform="rotate(' + deg + ' 150 150)">' + txt + '</text>';
    };
    el.innerHTML = bar('قیبلە') +
      '<div class="wrap"><div class="card"><div class="compass-wrap">' +
        '<div class="compass" id="qBox"><span class="fixed"></span>' +
          '<svg class="dial" id="qDial" viewBox="0 0 300 300" style="color:var(--ink)">' +
            '<circle cx="150" cy="150" r="146" fill="var(--surface-2)" stroke="var(--line)" stroke-width="2" class="ring"/>' + ticks +
            label('باکوور', 0) + label('رۆژهەلات', 90) + label('باشوور', 180) + label('رۆژئاڤا', 270) +
            '<g transform="rotate(' + bearing.toFixed(2) + ' 150 150)">' +
              '<line x1="150" y1="150" x2="150" y2="62" stroke="var(--gold)" stroke-width="5" stroke-linecap="round"/>' +
              '<use href="#i-kaaba" x="128" y="38" width="44" height="44"/></g>' +
            '<circle cx="150" cy="150" r="9" fill="var(--blue)"/>' +
          '</svg></div>' +
        '<div class="qibla-deg">' + kn(bearing.toFixed(1)).replace('.', '٫') + '°</div>' +
        '<div class="muted" style="font:500 13px var(--f-ui);margin-top:-6px">ژ باکوورا راستەقینە</div>' +
        '<div id="qState" class="qibla-hint">مۆبایلێ ب ئاسۆیی بگرە و هێدی بزڤڕینە تا کەعبە بگەهیتە سەری.</div>' +
        '<div id="qWarn" class="qwarn" hidden></div>' +
      '</div></div>' +
      '<div class="card"><div class="row">' + icon('pin') + '<div class="spacer"><b style="font:600 16px var(--f-ui)">' + esc(s.place) + '</b>' +
        '<div class="muted" style="font:400 13.5px var(--f-ui)">دویراهیا مەککەهێ: ' + kn(Math.round(km).toLocaleString('en').replace(/,/g, '٬')) + ' کم</div></div>' +
        '<button class="btn" id="qGps">' + icon('gps') + 'GPS</button><button class="btn" id="qCity">گوهۆڕین</button></div>' +
        '<div class="muted" id="qDecl" style="font:400 12.5px var(--f-ui);margin-top:8px"></div></div>' +
      '<div class="card qtips"><h2>' + icon('compass') + 'بۆ ئاراستەیەکا دروست</h2>' +
        '<p>١. مۆبایلێ ب ئاسۆیی ل سەر دەستی یان ل سەر مێزێ دانە.</p>' +
        '<p>٢. ژ ئاسن، موگناتیس، کۆمپیوتەر و ئۆتۆمبێلێ دویر بە.</p>' +
        '<p>٣. ئەگەر ئاراستە دروست نەبیت، مۆبایلێ وەک ژمارا ٨ ل هەوایێ بزڤڕینە دا قیبلەنامە رێک ببیت.</p>' +
        '<p>٤. بۆ جهەکێ دروستتر، ل سەر GPS بدە.</p></div></div>';
    $('#qCity', el).addEventListener('click', function () { P.citySheet(function () { P.rerender(); }); });
    $('#qGps', el).addEventListener('click', function () {
      if (!navigator.geolocation) { P.toast('GPS ل ڤێرێ نینە'); return; }
      P.toast('جهێ تە دهێتە دیتن…', 8000);
      navigator.geolocation.getCurrentPosition(function (pos) {
        P.setSetting('city', 'gps'); P.setSetting('place', 'جهێ من');
        P.setSetting('lat', pos.coords.latitude); P.setSetting('lng', pos.coords.longitude);
        P.toast('جهێ تە هاتە دیتن ✓'); P.rerender();
      }, function () { P.toast('نەشیا جهێ تە بزانم. GPS ڤەکە و رێ بدە ئەپێ.', 5000); },
      { enableHighAccuracy: true, timeout: 20000, maximumAge: 60000 });
    });

    var box = $('#qBox', el), dial = $('#qDial', el), state = $('#qState', el), warn = $('#qWarn', el);
    var heading = null, shown = 0, got = false, aligned = false;
    var wrap = function (d) { return ((d % 360) + 540) % 360 - 180; };
    // h: degrees from true north; acc: magnetometer accuracy (-1 unknown, 0-3); pitch/roll: tilt
    function update(h, acc, pitch, roll) {
      got = true;
      heading = heading == null ? h : (heading + wrap(h - heading) * 0.25 + 360) % 360;
      shown += wrap(-heading - shown);                // never spin the long way round 0°/360°
      dial.style.transform = 'rotate(' + shown.toFixed(1) + 'deg)';
      var diff = wrap(bearing - heading), off = Math.abs(diff);
      var flat = !(Math.abs(pitch) > 35 || Math.abs(roll) > 35);
      if (!flat) {
        aligned = false; box.classList.remove('aligned');
        state.className = 'qibla-hint'; state.textContent = 'مۆبایلێ ب ئاسۆیی بگرە، نە ب پێڤە.';
      } else if (off < 3) {
        if (!aligned) { aligned = true; P.vibrate([40, 40, 40]); }
        box.classList.add('aligned');
        state.className = 'qibla-ok'; state.textContent = 'تو بەرەڤ قیبلێ ی ✓';
      } else {
        aligned = false; box.classList.remove('aligned');
        state.className = 'qibla-hint';
        state.textContent = (diff > 0 ? 'بزڤڕە بەرەڤ دەستێ راستێ ↻ ' : 'بزڤڕە بەرەڤ دەستێ چەپێ ↺ ') + kn(Math.round(off)) + '°';
      }
      var msg = acc >= 0 && acc < 2 ? 'قیبلەنامە پێدڤی ب رێکخستنێ یە: مۆبایلێ چەند جاران وەک ژمارا ٨ بزڤڕینە.' : '';
      warn.hidden = !msg; warn.textContent = msg;
    }

    var N = window.PawanNative, nativeOn = false, evt = null;
    if (N && N.startCompass) {
      P.onHeading = function (h, acc, pitch, roll, decl) {
        update(h, acc, pitch, roll);
        $('#qDecl', el).textContent = 'جوداهیا باکوورا موگناتیسی و یا راستەقینە (' + kn(Math.abs(decl).toFixed(1)).replace('.', '٫') + '°) هاتە راستکرن.';
      };
      nativeOn = !!N.startCompass(s.lat, s.lng);
    }
    var check = null;
    function noCompassLater() {
      check = setTimeout(function () {
        if (!got) state.textContent = 'قیبلەنامە ل سەر ڤێ مۆبایلێ ناهێتە دیتن. ب ڤی دەرەجەیی (' + kn(Math.round(bearing)) + '°) ژ باکوورێ ب ئاراستەیا میلێن دەمژمێرێ بزڤڕە.';
      }, 3000);
    }
    if (!nativeOn) {
      // browsers and iPhone: the web compass reads magnetic north; add the declination for true north
      evt = 'ondeviceorientationabsolute' in window ? 'deviceorientationabsolute' : 'deviceorientation';
      var decl = P.declination ? P.declination(s.lat, s.lng) : 0;
      var onOrient = function (e) {
        var h = null;
        if (typeof e.webkitCompassHeading === 'number' && e.webkitCompassHeading >= 0) h = e.webkitCompassHeading;
        else if (e.absolute && typeof e.alpha === 'number') h = 360 - e.alpha;
        if (h == null) return;
        var ang = (screen.orientation && screen.orientation.angle) || window.orientation || 0;
        update((h + decl + ang + 720) % 360, -1, e.beta || 0, e.gamma || 0);
      };
      var startWeb = function () {
        window.addEventListener(evt, onOrient);
        if (decl) $('#qDecl', el).textContent = 'جوداهیا باکوورا موگناتیسی و یا راستەقینە (' + kn(Math.abs(decl).toFixed(1)).replace('.', '٫') + '°) هاتە راستکرن.';
        noCompassLater();
      };
      var DOE = window.DeviceOrientationEvent;
      if (DOE && typeof DOE.requestPermission === 'function') {
        // iPhone: the compass may only start after the user taps and allows it
        evt = 'deviceorientation';
        state.innerHTML = '<button class="btn btn-primary" id="qAllow">' + icon('compass') + 'ڤەکرنا قیبلەنامێ</button>';
        $('#qAllow', el).addEventListener('click', function () {
          DOE.requestPermission().then(function (r) {
            if (r === 'granted') {
              state.textContent = 'مۆبایلێ ب ئاسۆیی بگرە و هێدی بزڤڕینە تا کەعبە بگەهیتە سەری.';
              startWeb();
            } else {
              state.textContent = 'رێ ب قیبلەنامێ نەهاتە دان. پاوانێ دووبارە ڤەکە و «Allow» هەلبژێرە.';
            }
          }, function () { state.textContent = 'قیبلەنامە ڤەنەبوو. پاوانێ دووبارە ڤەکە و دووبارە بکە.'; });
        });
      } else {
        startWeb();
      }
    } else {
      noCompassLater();
    }
    return function () {
      clearTimeout(check);
      if (nativeOn) { try { N.stopCompass(); } catch (e) {} P.onHeading = null; }
      if (evt) window.removeEventListener(evt, onOrient);
    };
  };

  // =====================================================================
  // TASBIH
  // =====================================================================
  var DHIKR = ['سُبْحَانَ ٱللَّهِ', 'ٱلْحَمْدُ لِلَّهِ', 'ٱللَّهُ أَكْبَرُ', 'لَا إِلَٰهَ إِلَّا ٱللَّهُ', 'أَسْتَغْفِرُ ٱللَّهَ',
    'سُبْحَانَ ٱللَّهِ وَبِحَمْدِهِ', 'ٱللَّهُمَّ صَلِّ عَلَىٰ مُحَمَّدٍ', 'لَا حَوْلَ وَلَا قُوَّةَ إِلَّا بِٱللَّهِ'];
  V.tasbih = function (el) {
    var st = Object.assign({ i: 0, target: 33, counts: {}, total: 0 }, P.load('tasbih', {}));
    var R = 2 * Math.PI * 47;
    el.innerHTML = bar('تەسبیح') +
      '<div class="wrap"><div class="chips" id="tChips">' + DHIKR.map(function (d, i) { return '<button class="chip" data-i="' + i + '">' + d + '</button>'; }).join('') + '</div>' +
      '<div class="dhikr" id="tText"></div>' +
      '<div class="counter"><button id="tBtn" aria-label="ژماردن">' +
        '<svg class="ring" viewBox="0 0 100 100"><circle cx="50" cy="50" r="47" fill="none" stroke="var(--line)" stroke-width="3"/>' +
        '<circle id="tRing" cx="50" cy="50" r="47" fill="none" stroke="var(--gold)" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="' + R + '" stroke-dashoffset="' + R + '"/></svg>' +
        '<span><span class="count" id="tCount"></span><br><span class="of" id="tOf"></span></span></button></div>' +
      '<div class="seg" id="tTarget"><button data-v="33">٣٣</button><button data-v="99">٩٩</button><button data-v="100">١٠٠</button><button data-v="0">∞</button></div>' +
      '<div class="tasbih-foot"><span class="muted" id="tTotal" style="font:500 14px var(--f-ui)"></span>' +
        '<button class="btn" id="tReset">' + icon('reset') + 'دەستپێکرن ژ نوو</button></div></div>';

    function paint() {
      var c = st.counts[st.i] || 0, t = st.target;
      $('#tText', el).textContent = DHIKR[st.i];
      $('#tCount', el).textContent = kn(t ? (c % t === 0 && c ? t : c % t) : c);
      $('#tOf', el).textContent = t ? 'ژ ' + kn(t) + (c >= t ? ' – خول ' + kn(Math.ceil(c / t)) : '') : '';
      var frac = t ? ((c % t === 0 && c) ? 1 : (c % t) / t) : 0;
      $('#tRing', el).setAttribute('stroke-dashoffset', (R * (1 - frac)).toFixed(1));
      $('#tTotal', el).textContent = 'هەمی ژماردن: ' + kn(st.total);
      $$('#tChips .chip', el).forEach(function (b) { b.setAttribute('aria-pressed', +b.dataset.i === st.i); });
      $$('#tTarget button', el).forEach(function (b) { b.setAttribute('aria-pressed', +b.dataset.v === st.target); });
      P.save('tasbih', st);
    }
    $('#tBtn', el).addEventListener('click', function () {
      st.counts[st.i] = (st.counts[st.i] || 0) + 1; st.total++;
      if (st.target && st.counts[st.i] % st.target === 0) { P.vibrate([80, 60, 80]); P.toast('تەمام بوو ✓ ' + kn(st.target)); } else P.vibrate(12);
      paint();
    });
    $('#tChips', el).addEventListener('click', function (e) { var b = e.target.closest('.chip'); if (b) { st.i = +b.dataset.i; paint(); } });
    $('#tTarget', el).addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { st.target = +b.dataset.v; paint(); } });
    $('#tReset', el).addEventListener('click', function () { st.counts[st.i] = 0; paint(); });
    paint();
  };

  // =====================================================================
  // SETTINGS
  // =====================================================================
  // the Hijri date under the lock-screen clock (Android app): the app writes it into the lock-screen wallpaper, on the
  // user's own one, in Kurdish or English as they choose; the picture shown is the app's own drawing of it
  function hijriLockCard(el) {
    var sw = $('#sHijriLock', el), box = $('#sHl', el), ph = $('#sHlPhone', el);
    var st = null, want = false, imgKey = '';
    var now = new Date();
    $('.hl-clock i', el).textContent = now.getHours() + ':' + ('0' + now.getMinutes()).slice(-2);
    try { $('.hl-clock small', el).textContent = now.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }); } catch (e) {}
    function paint() {
      st = P.hijriLock();
      if (!st) return;
      sw.setAttribute('aria-checked', st.on);
      box.hidden = !(st.on || want);
      // the user's own wallpaper needs "all files access" once (Android 11 and later)
      $('#sHlAsk', el).hidden = !(want && !st.on && !st.read && st.ask);
      ph.hidden = !st.on;
      $$('#sHlLang button', el).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.v === st.lang); });
      if (box.hidden || !st.on) return;
      ph.style.height = Math.round(190 * st.h / st.w) + 'px';
      var key = st.bg + st.v + st.text + st.lang;
      if (key !== imgKey) { imgKey = key; try { $('#sHlImg', el).src = window.PawanNative.hijriLockPreview(); } catch (e) {} }
    }
    P.onHijriLock = function (ok) {
      if (!document.body.contains(el)) return;
      imgKey = '';
      paint();
      if (ok === false && st && st.bg === 'auto' && !st.on) P.toast('نەشیا وێنەیێ شاشەیا تە بهێتە خواندن', 3000);
      else if (ok === false) P.toast('نەشیا وێنەیێ شاشەیا قفلکری بهێتە گوهۆڕین', 3000);
      else if (ok === true && want && st && st.on) { want = false; P.toast('مێژوو ل ژێر دەمژمێرێ هاتە دانان. تەلەفونێ قفل بکە و ببینە', 3500); }
    };
    sw.addEventListener('click', function () {
      var s0 = P.hijriLock();
      if (!s0) return;
      if (!s0.on && want) { want = false; paint(); return; } // the switch again while asking: not now
      if (s0.on) {
        want = false;
        P.hijriLock({ on: false }); paint();
        P.toast('مێژوو ژ سەر شاشەیا قفلکری هاتە لابرن', 2200);
      } else if (!s0.ok) {
        P.toast('ئەڤ مۆبایلە رێ نادەت وێنەیێ شاشەیا قفلکری بهێتە گوهۆڕین', 3000);
      } else if (s0.read || s0.ask) {
        // on the wallpaper the phone has now: at once, or after the one-time permission (turned on when back)
        want = true;
        if (s0.read) P.hijriLock({ bg: 'auto', on: true });
        paint();
      } else if (s0.bg) {
        want = true; P.hijriLock({ on: true }); paint();
      } else { want = true; paint(); try { window.PawanNative.pickHijriPhoto(); } catch (e) {} } // Android 8.1 to 10
    });
    $('#sHlAllow', el).addEventListener('click', function () { try { window.PawanNative.openSystemSettings('files'); } catch (e) {} });
    $('#sHlLang', el).addEventListener('click', function (e) {
      var b = e.target.closest('button');
      if (b && st && b.dataset.v !== st.lang) { P.hijriLock({ lang: b.dataset.v }); paint(); }
    });
    paint();
  }

  V.settings = function (el) {
    var s = P.settings;
    document.body.classList.add('reading');
    el.innerHTML = bar('رێکخستن', { back: true }) +
      '<div class="wrap">' +
        '<div class="card"><h2>' + icon('sun') + 'رەنگ</h2><div class="seg" id="sTheme"><button data-v="auto">خۆکار</button><button data-v="light">رۆن</button><button data-v="dark">تاری</button></div></div>' +
        '<div class="card"><h2>' + icon('calendar') + 'رۆژا مانگا هیجری</h2><div class="seg" id="sHijri"><button data-v="-1">−' + kn(1) + ' رۆژ</button><button data-v="0">ئوم ئەلقورا</button><button data-v="1">+' + kn(1) + ' رۆژ</button></div>' +
          '<div class="label" id="sHijriNow"></div>' +
          (P.hijriLockSupported() ? '<button type="button" class="sw-row" role="switch" id="sHijriLock" aria-checked="false">' + icon('moon') +
            '<span><b>ل ژێر دەمژمێرا شاشەیا قفلکری</b><small>مێژوویا هجری ل سەر وێنەیێ شاشەیا قفلکری دهێتە نڤیسین و هەر شەڤ نوی دبت</small></span>' +
            '<em class="sw-st" aria-hidden="true"></em><i class="sw" aria-hidden="true"></i></button>' +
            '<div class="hlock" id="sHl" hidden>' +
              '<div class="hl-ask" id="sHlAsk" hidden><p class="note">دا مێژوو ل سەر وێنەیێ تە یێ نوکە بهێتە نڤیسین، جارەکێ رێ بدە ئەپ وی وێنەی ببینیت: ل پەرێ کو دێ ڤەبیت، <b dir="ltr">Allow access to manage all files</b> ڤەکە و بزڤڕە ڤێرە. ئەپ ب ڤێ رێپێدانێ تنێ وێنەیێ شاشەیێ دخوینیت.</p>' +
                '<button type="button" class="btn btn-primary wide" id="sHlAllow">رێپێدانێ بدە</button></div>' +
              '<div class="hl-phone" id="sHlPhone" aria-hidden="true"><img id="sHlImg" alt=""><b class="hl-clock"><i></i><small></small></b></div>' +
              '<p class="note small">ل سەر وێنەیێ تەلەفونا تە، ب خەتێ رقعە (یان ب ئنگلێزی)، و هەر شەڤ ب خۆ نوی دبت. ئەگەر وێنەیێ شاشەیا قفلکری بگوهۆڕی، دێ ل سەر یێ نوی ژی هێتە نڤیسین.</p>' +
            '</div>' +
            '<div class="label">زمانێ مێژوویێ</div><div class="seg sm" id="sHlLang"><button data-v="ku">کوردی</button><button data-v="en" dir="ltr">English</button></div>' +
            '<p class="note small">ویجێتا «مێژوویا هجری» ژی هەیە، ب هەمان خەتی: نڤیسینە وەک دەمژمێرێ، نە وێنە. ل سەر شاشەیا سەرەکی دانە، یان ل سامسۆنگێ ب Good Lock (LockStar) ل سەر شاشەیا قفلکری؛ هنگێ ئەڤ سویچە بتەمرینە دا مێژوو دوو جاران دیار نەبیت.</p>' : '') +
          '</div>' +
        '<div class="card"><h2>' + icon('quran') + 'قورئان</h2>' +
          '<div class="label">تەفسیر ل ژێر رووپەلی</div><div class="seg" id="sTr">' + TR_CHOICES + '</div><div class="seg-note" id="sTrNote"></div>' +
          '<div class="label">قارئ (گوهداریکرنا قورئانێ)</div><button class="act reciter-pick" id="sRec" type="button">' + icon('listen') + '<span class="spacer"></span>' + icon('chev') + '</button>' +
          '<div class="lrow"><span>پشتی سوورەتێ، سوورەتا پشتی ب خۆ دهێتە خواندن</span><div class="seg" id="sRecAuto"><button data-v="1">بەلێ</button><button data-v="0">نە</button></div></div>' +
          '<div id="sTaf">' + (P.tafRow ? P.tafRow() : '') + '</div>' +
          (P.dl && P.dl.supported ? '<a class="act reciter-pick" href="#/downloads">' + icon('download') + '<span>دابەزاندن بۆ گوهداریکرنا بێ ئینتەرنێت</span><span class="spacer"></span>' + icon('chev') + '</a>' : '') +
          '<div class="label">قەبارێ تەفسیرێ</div><input class="range" id="sTs" type="range" min="13" max="24" value="' + s.trSize + '">' +
          '<div class="ayah" style="border:0;padding:8px 0 0"><div class="tr">ب ناڤێ ئەللاهی ئەز دەست پێ دکەم، دا ئەو هاریکارییا من ل سەر خواندنێ بکەت…</div></div></div>' +
        (P.socialHtml() ? '<div class="card"><h2>' + icon('share') + 'پەیجێن مە</h2>' + P.socialHtml() + '</div>' : '') +
        '<div class="card about"><h2>' + icon('star') + 'دەربارەی ئەپێ</h2>' +
          '<p><b>پاوان</b> – ڤەرژن ' + kn('6.3.18') + '</p>' +
          '<p>رووپەلێن قورئانێ: مسحەفا مەدینێ یا کۆمپلێکسا مەلک فەهد (KFGQPC)، ب خەتێ وێ «KFGQPC HAFS Uthmanic Script» (بێ بەرامبەر، وەک خۆ و بێ گوهۆڕین)؛ ڕێزێن رووپەلان ژ quran.com.</p>' +
          '<p>دەقێ کۆپیکرن و لێگەڕیانێ: ژ Tanzil (tanzil.net)، ب رەسما عوسمانی.</p>' +
          '<p>تەفسیرا ساناهی (التفسیر المیسر): وەرگێڕانا کرمانجی یا مامۆستا تەحسین ئیبراهیم دۆسکی، ب دەستویرا وی (چاپا دووێ، ' + kn('2008') + '). دانان ب عەرەبی: هژمارەکا زانایان ب چاڤدێریا د. عبد اللە الترکی. پەیڤ وەک خۆ نە و چ تشت لێ نەهاتییە گوهۆڕین.</p>' +
          '<p>دەنگێ قارئان و دەمێن ئایەتان: mp3quran.net و archive.org (ب ئینتەرنێتێ، یان ژ سوورەتێن تە دابەزاندین).</p>' +
          '<p>تەفسیرا دەنگی: دەنگێ مامۆستا تەحسین ئیبراهیم دۆسکی ژ دەرسێن وی، ب تنێ دەنگێ قارئی ژێ هاتییە برین و بۆ هەر ئایەتەکێ ب جودا هاتییە کرن، بۆ هەمی قورئانێ. ل پەڕا دابەزاندنێ دشێی بۆ بێ ئینتەرنێت دابەزینی.</p>' +
          '<p>دەمێن بانگێ ب حسابکرنا ستێرناسی دهێنە دیتن و بێ ئینتەرنێت دئیشن.</p>' +
          '<p>بانگا رعد کوردی، بانگا مەککەهێ و بانگا مەدینێ: فایلێن خودانێ ئەپی. بانگێن عەلی ئەحمەد مولا: تۆمارێن مزگەفتا حەرام ژ archive.org. دەنگێن دی ژ Wikimedia Commons: «بانگا مزگەفتێ» ژ Andrewler (CC BY-SA 4.0، دوعایا دوماهیێ هاتییە ژێبرن)؛ صباح فخری (Public domain). دەنگ ب تنێ هاتینە کورتکرن و وەکهەڤکرن.</p>' +
          '<p>خەتێ رقعە یێ مێژوویا هجری (شاشەیا قفلکری و ویجێت): Aref Ruqaa (SIL Open Font License 1.1).</p>' +
          '<p>زکر و دوعا: «حصن المسلم» یا سەعید ئەلقەحطانی، ژ Islamic Pro Azkar API (MIT).</p>' +
          '<p>دەرس و کتێبێن سەیدای: <a href="#" id="sSite">pawankurdi.pages.dev</a></p></div>' +
      '</div>';
    bindBack(el);
    function seg(id, key) {
      var box = $(id, el);
      var paint = function () { $$('button', box).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.v === s[key]); }); };
      paint();
      box.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { P.setSetting(key, b.dataset.v); paint(); } });
    }
    seg('#sTheme', 'theme'); seg('#sTr', 'trans'); seg('#sHijri', 'hijriAdj');
    var paintTr = function () { $('#sTrNote', el).innerHTML = trNote(s.trans); };
    paintTr();
    $('#sTr', el).addEventListener('click', paintTr);
    var paintHijri = function () { $('#sHijriNow', el).textContent = 'ئەڤرۆ: ' + P.hijri(new Date()); };
    paintHijri();
    $('#sHijri', el).addEventListener('click', paintHijri);
    if (P.hijriLockSupported()) hijriLockCard(el);
    var paintRec = function () {
      $('#sRec .spacer', el).textContent = P.reciter().name;
      $$('#sRecAuto button', el).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.v === (s.recAuto === false ? '0' : '1')); });
    };
    paintRec();
    $('#sRec', el).addEventListener('click', function () { P.reciterSheet(paintRec); });
    $('#sTaf', el).addEventListener('click', function (e) { if (P.tafClick) P.tafClick(e, el); });
    $('#sRecAuto', el).addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      P.setSetting('recAuto', b.dataset.v === '1'); paintRec();
    });
    $('#sTs', el).addEventListener('input', function (e) { P.setSetting('trSize', +e.target.value); });
    $('#sSite', el).addEventListener('click', function (e) { e.preventDefault(); P.openExternal('https://pawankurdi.pages.dev/'); });
    return function () { document.body.classList.remove('reading'); };
  };
})();
