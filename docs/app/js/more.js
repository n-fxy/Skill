/* Adhan settings card, and the "more" section: adhkar, 99 names, Islamic calendar, monthly timetable. */
(function () {
  'use strict';
  var P = window.Pawan, Q = P.Q, $ = P.$, $$ = P.$$, esc = P.esc, icon = P.icon, kn = P.kn, V = P.views;

  function bar(title, back, actions) {
    return '<header class="bar">' +
      (back ? '<button class="icon-btn" data-back aria-label="پاش">' + icon('back') + '</button>' : '<span style="width:8px"></span>') +
      '<h1>' + title + '</h1>' + (actions || '') + '</header>';
  }
  function bindBack(el) { $$('[data-back]', el).forEach(function (b) { b.addEventListener('click', function () { P.goBack(); }); }); }
  function getJSON(url) { return fetch(url).then(function (r) { return r.json(); }); }

  // =====================================================================
  // ADHAN CARD (inside the prayer-times screen)
  // =====================================================================
  var FIVE = ['fajr', 'dhuhr', 'asr', 'maghrib', 'isha'];
  // muezzin recordings bundled in the app (res/raw); ids must match Adhan.voiceRes in Java
  P.VOICES = [
    { id: 'raad', name: 'رعد کوردی', sub: 'بانگا هێدی و درێژ', len: '٤:٣٨' },
    { id: 'raad2', name: 'رعد کوردی – کەرکوک', sub: 'بانگەکا دی یا وی، کورتتر', len: '٣:٠٨' },
    { id: 'shakoor', name: 'رمضان شکور', sub: 'رەحمەتا خودێ لێ بیت', len: '٢:٢١' },
    { id: 'makkah', name: 'بانگا مەککەهێ', sub: 'ل سپێدێ دگەل «الصلاة خير من النوم»', len: '٣:٢٦' },
    { id: 'makkah_short', name: 'بانگا مەککەهێ یا کورت', sub: 'چار جاران «الله أكبر»', len: '٠:٣٦' },
    { id: 'mulla', name: 'عەلی ئەحمەد مولا', sub: 'بانگبێژێ مزگەفتا حەرام، ل سپێدێ دگەل «الصلاة خير من النوم»', len: '٣:٥٨' },
    { id: 'mulla_short', name: 'عەلی ئەحمەد مولا یا کورت', sub: 'چار جاران «الله أكبر»', len: '٠:٣٨' },
    { id: 'madinah', name: 'بانگا مەدینێ', sub: 'بانگا مزگەفتا پێغەمبەری', len: '٣:٤٩' },
    { id: 'madinah_short', name: 'بانگا مەدینێ یا کورت', sub: 'چار جاران «الله أكبر»', len: '٠:٣٩' },
    { id: 'v1', name: 'بانگا مزگەفتێ', sub: 'دەنگێ نەرم و درێژ', len: '٢:٣٨' },
    { id: 'fakhri', name: 'صباح فخری', sub: 'ب ئاوازا حەلەبێ', len: '٢:٣٧' }
  ];
  function nameOf(k) { return P.PRAYERS.filter(function (p) { return p.key === k; })[0].name; }

  // built-in voices plus the recordings the user added on this phone
  function allVoices() {
    var list = P.VOICES.slice();
    if (P.hasNative() && window.PawanNative.customVoices) {
      try {
        JSON.parse(window.PawanNative.customVoices()).forEach(function (c) {
          var sec = Math.round((c.ms || 0) / 1000);
          list.push({ id: c.id, name: c.name, sub: 'ژ مۆبایلا تە', len: kn(Math.floor(sec / 60)) + ':' + kn(('0' + sec % 60).slice(-2)), custom: true });
        });
      } catch (e) {}
    }
    return list;
  }

  // things that stop the adhan from sounding on a real phone, each with a fix button
  function chk(ok, text, fix) {
    return '<div class="chk ' + (ok ? 'ok' : 'bad') + '"><i>' + (ok ? '✓' : '!') + '</i><span>' + text + '</span>' +
      (fix ? '<button class="btn btn-primary sm" data-fix="' + fix[0] + '">' + fix[1] + '</button>' : '') + '</div>';
  }
  P.adhanProblems = function (st) {
    return !!st && (!st.notify || st.battery === false || st.exact === false || st.alarmVol === 0);
  };
  function checks(st) {
    var s = P.settings, out = [];
    out.push(st.notify ? chk(true, 'ئاگەهداری ڤەکرینە')
      : chk(false, 'ئاگەهداری گرتینە، دوگمەیا راوەستاندنا بانگێ دیار نابیت', ['notify', 'ڤەکرن']));
    if (st.battery !== undefined) {
      out.push(st.battery ? chk(true, 'باتری: پاوان ب ئازادی کار دکەت')
        : chk(false, 'باتری: مۆبایل دشێت پاوانێ بنڤینیت و بانگ نەهێت', ['battery', 'چارەسەرکرن']));
    }
    if (st.exact === false) out.push(chk(false, 'رێ ب ئالارمێن ب دەم نەهاتیە دان', ['exact', 'رێدان']));
    if (st.fsi === false) out.push(chk(false, 'شاشێ بانگێ (ڕەسم) ل سەر شاشا گرتی دیار نابیت', ['fsi', 'ڤەکرن']));
    if (st.overlay === false) out.push(chk(false, 'شاشێ بانگێ ب خۆ دیار نابیت دەمێ تو مۆبایلێ ب کار دئینی. «Appear on top» ڤەکە', ['overlay', 'ڤەکرن']));
    else if (st.overlay) out.push(chk(true, 'شاشێ بانگێ ب خۆ دیار دبیت'));
    if (st.alarmVol === 0) out.push(chk(false, 'دەنگێ ئالارمێ (Alarm) ل سەر سفرێ یە، ژ دوگمەیێن دەنگی یان رێکخستنێن دەنگی بلند بکە'));
    var quiet = st.dnd ? 'نەبێزارکرن (Do Not Disturb)' : st.ringer === 'vibrate' ? 'لەرزینێ' : st.ringer === 'silent' ? 'بێدەنگیێ' : '';
    if (quiet) {
      out.push(s.loud !== false ? chk(true, 'مۆبایل ل سەر ' + quiet + ' یە، بەلێ بانگ دێ هەر ب دەنگ هێت')
        : chk(false, 'مۆبایل ل سەر ' + quiet + ' یە، ب تنێ ئاگەهداری دێ هێت'));
    }
    return '<div class="chks">' + out.join('') + '</div>';
  }
  // phones that put apps to sleep even after the battery permission
  function makerTip(st) {
    var m = st.maker || '';
    if (m.indexOf('samsung') > -1) return 'ل سەر سامسونگێ ژی: Settings ← Battery ← Background usage limits ← Never sleeping apps، و پاوانێ زێدە بکە.';
    if (/xiaomi|redmi|poco/.test(m)) return 'ل سەر شاومی ژی: زانیاریێن ئەپی ← Autostart ڤەکە، و Battery saver ← No restrictions.';
    if (/huawei|honor/.test(m)) return 'ل سەر هواوی ژی: Settings ← Battery ← App launch ← پاوان ← Manage manually، و هەر سێ ڤەکە.';
    if (/oppo|realme|vivo|oneplus/.test(m)) return 'ل سەر ڤێ مۆبایلێ ژی: زانیاریێن ئەپی ← Battery ← Allow background activity ڤەکە.';
    return '';
  }

  var testAt = 0; // when the one-minute test adhan is due
  P.adhanCard = function (box) {
    var s = P.settings, poll = null;
    function paint() {
      var st = P.adhanStatus(), native = P.hasNative(), N = window.PawanNative, status, loud = s.loud !== false;
      var W = !native && P.webAudio, canPlay = native || !!W;
      if (W) {
        var nx = P.nextPrayer(new Date());
        status = '<p class="note ok">بانگا بێت: <b>' + nx.p.name + '</b> – ' + P.fmtTime(nx.at) + '</p>' +
          '<p class="note small" style="margin-top:0">ل سەر ئایفۆنێ، بانگ ب تنێ دهێت دەمێ پاوان ڤەکری بیت و شاشە هەلکری بیت.</p>';
      } else if (!native || !st) {
        status = '<p class="note">بانگ ب تنێ ل سەر مۆبایلێ د ئەپێ پاوان دا دئیشیت.</p>';
      } else if (st.next) {
        status = '<p class="note ok">بانگا بێت: <b>' + nameOf(st.next) + '</b> – ' + P.fmtTime(new Date(st.at)) + '</p>';
      } else {
        status = '<p class="note">هەمی بانگ ڤەمراندینە.</p>';
      }
      var tip = st ? makerTip(st) : '';
      var testing = testAt && Date.now() < testAt + 5 * 60000;
      box.innerHTML = '<h2>' + icon('mosque') + 'بانگ و ئاگەهداری</h2>' + status +
        (native && st ? checks(st) + (tip ? '<p class="note small">' + tip + '</p>' : '') : '') +
        (native ? '<div class="lrow"><span>بانگ ب دەنگ بهێت، تەنانەت دەمێ مۆبایل ل سەر لەرزینێ یان بێدەنگیێ بیت</span>' +
          '<div class="seg sm" data-loud><button data-v="1" aria-pressed="' + loud + '">بەلێ</button>' +
          '<button data-v="0" aria-pressed="' + !loud + '">نە</button></div></div>' : '') +
        '<div class="arows">' + FIVE.map(function (k) {
          var m = s.adhan[k] || 'adhan';
          return '<div class="arow"><span>' + nameOf(k) + '</span><div class="seg sm" data-k="' + k + '">' +
            '<button data-v="adhan" aria-pressed="' + (m === 'adhan') + '">بانگ</button>' +
            '<button data-v="notify" aria-pressed="' + (m === 'notify') + '">ئاگەهداری</button>' +
            '<button data-v="off" aria-pressed="' + (m === 'off') + '">نە</button></div></div>';
        }).join('') + '</div>' +
        '<div class="label">بانگبێژ</div><div class="voices">' + allVoices().map(function (v) {
          var on = (s.voice || 'raad') === v.id;
          return '<div class="voice' + (on ? ' on' : '') + '" data-voice="' + v.id + '">' +
            '<span class="radio"></span><div class="spacer"><b>' + esc(v.name) + '</b><small>' + esc(v.sub) + ' – ' + v.len + '</small></div>' +
            (v.custom ? '<button class="icon-btn del" data-del="' + v.id + '" aria-label="ژێبرن">' + icon('close') + '</button>' : '') +
            (canPlay ? '<button class="icon-btn play" data-play="' + v.id + '" aria-label="گوهداریکرن">' + icon('play') + '</button>' : '') + '</div>';
        }).join('') + '</div>' +
        (native && N.pickAdhanFile ? '<button class="btn add-voice" id="adAdd">+ زێدەکرنا بانگەکێ ژ مۆبایلا خۆ</button>' : '') +
        (native && N.testAdhan ? '<div class="test-box">' +
          (testing ? '<p class="note ok">تاقیکرن: بانگ دێ ل <b>' + P.fmtTime(new Date(testAt)) + '</b> هێت. ئەپێ بگرە و شاشێ ڤەمرینە، و چاڤەرێ بە.</p>' : '') +
          (N.adhanNow ? '<button class="btn btn-primary wide" id="adNow">' + icon('play') + 'دیتنا شاشێ بانگێ نوکە</button>' : '') +
          '<button class="btn wide" id="adTest">' + icon('play') + 'تاقیکرنا بانگێ پشتی ١ خولەکێ</button>' +
          '<p class="note small">بۆ کو بزانی بانگ ل سەر مۆبایلا تە دهێت: دوگمێ بکە، ئەپێ بگرە و شاشێ ڤەمرینە. پشتی خولەکەکێ دڤێت بانگ بهێت.</p></div>' : '') +
        ((native && st && st.playing) || (W && W.playing()) ? '<div class="row" style="margin-top:10px"><button class="btn" id="adStop">' + icon('close') + 'راوەستاندنا بانگێ</button></div>' : '');
      var stop = $('#adStop', box);
      if (stop) stop.addEventListener('click', function () { if (W) W.stop(); else window.PawanNative.stopAdhan(); setTimeout(paint, 500); });
    }
    box.addEventListener('click', function (e) {
      var N = window.PawanNative;
      if (e.target.closest('#adAdd')) { N.pickAdhanFile(); return; }
      if (e.target.closest('#adNow')) { N.adhanNow(); setTimeout(paint, 1500); return; }
      if (e.target.closest('#adTest')) {
        P.syncAdhan();
        testAt = N.testAdhan();
        P.toast('باشە! نوکە ئەپێ بگرە و شاشێ ڤەمرینە، پشتی ١ خولەکێ بانگ دێ هێت', 4500);
        paint();
        return;
      }
      var fix = e.target.closest('[data-fix]');
      if (fix) {
        if (fix.dataset.fix === 'notify') N.requestNotifications(); else N.openSystemSettings(fix.dataset.fix);
        return;
      }
      var del = e.target.closest('[data-del]');
      if (del) {
        e.stopPropagation();
        var id = del.dataset.del;
        P.confirm('ئەڤ بانگە ژێببەی؟', 'بەلێ، ژێببە', function () {
          N.deleteVoice(id);
          if (s.voice === id) P.setSetting('voice', 'raad');
          paint();
        });
        return;
      }
      var pl = e.target.closest('[data-play]');
      if (pl) {
        if (P.hasNative()) N.previewAdhan(pl.dataset.play); else if (P.webAudio) P.webAudio.play(pl.dataset.play, null);
        setTimeout(paint, 700); return;
      }
      var vo = e.target.closest('[data-voice]');
      if (vo) { P.setSetting('voiceChosen', true); P.setSetting('voice', vo.dataset.voice); paint(); return; }
      var b = e.target.closest('.seg.sm button'); if (!b) return;
      if (b.parentNode.hasAttribute('data-loud')) { P.setSetting('loud', b.dataset.v === '1'); paint(); return; }
      var modes = Object.assign({}, s.adhan); modes[b.parentNode.dataset.k] = b.dataset.v;
      P.setSetting('adhan', modes);
      if (b.dataset.v !== 'off' && P.hasNative()) {
        var st = P.adhanStatus(); if (st && !st.notify) N.requestNotifications();
      }
      paint();
    });
    paint();
    P.onNative = paint;
    poll = setInterval(paint, 5000);
    return function () { clearInterval(poll); if (P.onNative === paint) P.onNative = null; };
  };

  // =====================================================================
  // MORE
  // =====================================================================
  V.more = function (el) {
    var tiles = [
      ['#/azkar', 'hands', 'زکر و دوعا', 'حصن المسلم'],
      ['#/tasbih', 'beads', 'تەسبیح', 'ژماردنا زکران'],
      ['#/names', 'star', 'ناڤێن خودێ', '٩٩ ناڤێن جوان'],
      ['#/calendar', 'calendar', 'رۆژێن پیرۆز', 'رەمەزان، جەژن...'],
      ['#/month', 'table', 'خشتەیا مانگانە', 'دەمێن بانگێ یێن مانگێ'],
      ['#/quran?tab=bm', 'bookmark', 'نیشانکری', 'ئایەتێن تە'],
      ['#/settings', 'gear', 'رێکخستن', 'رەنگ، نڤیسین'],
      ['#/qibla', 'compass', 'قیبلە', 'ئاراستەیا کەعبێ']
    ];
    el.innerHTML = bar('زێدەتر') + '<div class="wrap"><div class="grid2">' + tiles.map(function (t) {
      return '<a class="tile big" href="' + t[0] + '">' + icon(t[1]) + '<b>' + t[2] + '</b><small>' + t[3] + '</small></a>';
    }).join('') + '</div>' +
      (P.socialHtml() ? '<div class="card"><h2>' + icon('share') + 'پەیجێن مە</h2>' + P.socialHtml() + '</div>' : '') + '</div>';
  };

  // =====================================================================
  // ADHKAR (Hisn al-Muslim)
  // =====================================================================
  var AZ = null;
  function loadAzkar() { return AZ ? Promise.resolve(AZ) : getJSON('data/azkar.json').then(function (d) { AZ = d; return d; }); }
  var FEATURED = [27, 25, 28, 1, 10, 13, 96, 69];

  V.azkar = function (el, params) {
    if (params.id) return azkarCategory(el, parseInt(params.id, 10));
    document.body.classList.add('reading');
    el.innerHTML = bar('زکر و دوعا', true) +
      '<div class="wrap"><label class="field">' + icon('search') + '<input id="azq" type="search" placeholder="لێگەریان د زکران دا…"></label>' +
      '<div class="chips" id="azf"></div><div class="list" id="azl"></div>' +
      '<p class="note small" style="text-align:center">ژ پەرتووکا «حصن المسلم» یا سەعید ئەلقەحطانی.</p></div>';
    bindBack(el);
    loadAzkar().then(function (all) {
      var byId = {}; all.forEach(function (c) { byId[c.i] = c; });
      $('#azf', el).innerHTML = FEATURED.filter(function (i) { return byId[i]; }).map(function (i) {
        return '<a class="chip ui" href="#/azkar/' + i + '">' + esc(byId[i].t) + '</a>';
      }).join('');
      function paint() {
        var q = P.norm($('#azq', el).value.trim());
        var rows = all.filter(function (c) { return !q || P.norm(c.t).indexOf(q) > -1 || c.z.some(function (z) { return P.norm(z[0]).indexOf(q) > -1; }); });
        $('#azl', el).innerHTML = rows.length ? rows.map(function (c) {
          return '<a class="item" href="#/azkar/' + c.i + '"><span class="badge-star">' + icon('star') + '<b>' + kn(c.z.length) + '</b></span>' +
            '<div class="main"><div class="title az-title">' + esc(c.t) + '</div></div>' + icon('chev') + '</a>';
        }).join('') : '<div class="empty">چ نەهاتە دیتن</div>';
      }
      paint();
      $('#azq', el).addEventListener('input', paint);
    });
    return function () { document.body.classList.remove('reading'); };
  };

  function azkarCategory(el, id) {
    document.body.classList.add('reading');
    el.innerHTML = bar('…', true, '<button class="icon-btn" id="azReset" aria-label="ژ نوو">' + icon('reset') + '</button>') + '<div class="wrap" id="azBody"></div>';
    bindBack(el);
    loadAzkar().then(function (all) {
      var c = all.filter(function (x) { return x.i === id; })[0];
      if (!c) { $('#azBody', el).innerHTML = '<div class="empty">نەهاتە دیتن</div>'; return; }
      $('.bar h1', el).textContent = c.t;
      var left = c.z.map(function (z) { return z[1]; });
      function card(i) {
        var z = c.z[i], done = left[i] === 0;
        return '<article class="card zikr' + (done ? ' done' : '') + '" data-i="' + i + '">' +
          '<div class="ztext">' + esc(z[0]) + '</div>' +
          '<div class="zfoot"><span class="tag">' + (z[1] > 1 ? '×' + kn(z[1]) : 'ئێک جار') + '</span><span class="spacer"></span>' +
          '<span class="zcount">' + (done ? '✓' : kn(left[i])) + '</span></div></article>';
      }
      function paintAll() { $('#azBody', el).innerHTML = c.z.map(function (z, i) { return card(i); }).join('') +
        '<p class="note small" style="text-align:center">ل سەر زکری بدە دا بهێتە ژماردن.</p>'; }
      paintAll();
      $('#azBody', el).addEventListener('click', function (e) {
        var art = e.target.closest('.zikr'); if (!art) return;
        var i = +art.dataset.i; if (left[i] === 0) return;
        left[i]--; P.vibrate(left[i] === 0 ? 60 : 10);
        art.outerHTML = card(i);
      });
      $('#azReset', el).addEventListener('click', function () { left = c.z.map(function (z) { return z[1]; }); paintAll(); });
    });
    return function () { document.body.classList.remove('reading'); };
  }

  // =====================================================================
  // 99 NAMES
  // =====================================================================
  V.names = function (el) {
    document.body.classList.add('reading');
    el.innerHTML = bar('ناڤێن خودێ یێن جوان', true) + '<div class="wrap"><div class="card ayah-day" id="nmA"></div><div class="names" id="nm"></div></div>';
    bindBack(el);
    Q.surah(7).then(function (d) {
      $('#nmA', el).innerHTML = '<div class="ar">' + P.Q.html(d.a[179]) + '</div><div class="ref">الأعراف – ' + kn(180) + '</div>';
    });
    getJSON('data/names.json').then(function (list) {
      $('#nm', el).innerHTML = list.map(function (n, i) {
        return '<div class="name"><span class="n">' + kn(i + 1) + '</span><span class="ar">' + esc(n) + '</span></div>';
      }).join('');
    });
    return function () { document.body.classList.remove('reading'); };
  };

  // =====================================================================
  // ISLAMIC CALENDAR
  // =====================================================================
  var EVENTS = [
    [1, 1, 'سەری سالا کۆچی'], [1, 10, 'رۆژا عاشوورا'], [9, 1, 'دەستپێکا رەمەزانێ'],
    [9, 21, 'دەهە شەڤێن دوماهیێ یێن رەمەزانێ', 1], [10, 1, 'جەژنا رەمەزانێ'], [12, 9, 'رۆژا عەرەفێ'], [12, 10, 'جەژنا قوربانێ']
  ];
  var hijriFmt = null;
  function hijriParts(d) {
    try {
      hijriFmt = hijriFmt || new Intl.DateTimeFormat('en-u-ca-islamic-umalqura', { day: 'numeric', month: 'numeric', year: 'numeric' });
      var o = {}; hijriFmt.formatToParts(P.hijriDay(d)).forEach(function (p) { o[p.type] = p.value; });
      return { y: parseInt(o.year, 10), m: parseInt(o.month, 10), d: parseInt(o.day, 10) };
    } catch (e) { return null; }
  }
  P.upcomingEvents = function (from, days) {
    var out = [], seen = {}, base = new Date(from.getFullYear(), from.getMonth(), from.getDate(), 12);
    for (var i = 0; i < days; i++) {
      var day = new Date(base.getFullYear(), base.getMonth(), base.getDate() + i, 12), h = hijriParts(day);
      if (!h) return out;
      EVENTS.forEach(function (ev) {
        var k = h.y + '-' + ev[0] + '-' + ev[1];
        if (h.m === ev[0] && h.d === ev[1] && !seen[k]) {
          seen[k] = 1;
          if (ev[3]) {
            if (i === 0) return; // tonight's eve was yesterday
            out.push({ date: new Date(day.getFullYear(), day.getMonth(), day.getDate() - 1, 12), name: ev[2], days: i - 1, h: h, night: true });
          } else {
            out.push({ date: day, name: ev[2], days: i, h: h });
          }
        }
      });
    }
    return out;
  };
  V.calendar = function (el) {
    document.body.classList.add('reading');
    var now = new Date();
    el.innerHTML = bar('رۆژێن پیرۆز', true) +
      '<div class="wrap"><div class="card today"><div class="big">' + esc(P.hijri(now)) + '</div><div class="muted">' + esc(P.gregorian(now)) + '</div></div>' +
      '<div class="list" id="evl"></div>' +
      '<p class="note small">رۆژ ل دویڤ رۆژژمێرا «ئوم ئەلقورا» نە. ل دویڤ دیتنا هەیڤێ، دبیت ل وەلاتێ تە ئێک رۆژ جودا بیت.</p></div>';
    bindBack(el);
    var ev = P.upcomingEvents(now, 400);
    $('#evl', el).innerHTML = ev.length ? ev.map(function (e) {
      return '<div class="item"><span class="badge-star">' + icon('star') + '<b>' + kn(e.h.d) + '</b></span>' +
        '<div class="main"><div class="title">' + esc(e.name) + '</div><div class="sub">' + (e.night ? 'ئێڤارا ' : '') + esc(P.gregorian(e.date)) + '</div></div>' +
        '<span class="days">' + (e.days === 0 ? 'ئەڤرۆ' : e.days === 1 ? 'سوبەهی' : 'پشتی ' + kn(e.days) + ' رۆژان') + '</span></div>';
    }).join('') : '<div class="empty">رۆژژمێرا کۆچی ل سەر ڤێ مۆبایلێ نینە.</div>';
    return function () { document.body.classList.remove('reading'); };
  };

  // =====================================================================
  // MONTHLY TIMETABLE
  // =====================================================================
  V.month = function (el) {
    document.body.classList.add('reading');
    var now = new Date(), ym = new Date(now.getFullYear(), now.getMonth(), 1);
    el.innerHTML = bar('خشتەیا مانگانە', true) +
      '<div class="wrap"><div class="card"><div class="daynav"><button class="icon-btn" id="mPrev" aria-label="مانگا بەری">' + icon('prev') + '</button>' +
      '<div class="d" id="mTitle"></div><button class="icon-btn" id="mNext" aria-label="مانگا پشتی">' + icon('next') + '</button></div></div>' +
      '<div class="card tablecard"><table class="month" id="mTable"></table></div></div>';
    bindBack(el);
    function paint() {
      var s = P.settings, y = ym.getFullYear(), m = ym.getMonth(), n = new Date(y, m + 1, 0).getDate();
      $('#mTitle', el).innerHTML = esc(P.MONTHS[m] + ' ' + kn(y)) + '<small>' + esc(s.place) + '</small>';
      var head = '<thead><tr><th>رۆژ</th>' + P.PRAYERS.map(function (p) { return '<th>' + p.name + '</th>'; }).join('') + '</tr></thead>';
      var rows = '';
      for (var d = 1; d <= n; d++) {
        var date = new Date(y, m, d), t = P.prayerTimes(date, s.lat, s.lng, s.method, s.asr, s.adj);
        var cls = (date.toDateString() === now.toDateString() ? 'on ' : '') + (date.getDay() === 5 ? 'fri' : '');
        rows += '<tr class="' + cls + '"><td>' + kn(d) + '</td>' + P.PRAYERS.map(function (p) { return '<td>' + P.fmtTime(t[p.key]) + '</td>'; }).join('') + '</tr>';
      }
      $('#mTable', el).innerHTML = head + '<tbody>' + rows + '</tbody>';
    }
    $('#mPrev', el).addEventListener('click', function () { ym = new Date(ym.getFullYear(), ym.getMonth() - 1, 1); paint(); });
    $('#mNext', el).addEventListener('click', function () { ym = new Date(ym.getFullYear(), ym.getMonth() + 1, 1); paint(); });
    paint();
    var on = $('#mTable tr.on', el); if (on) on.scrollIntoView({ block: 'center' });
    return function () { document.body.classList.remove('reading'); };
  };
})();
