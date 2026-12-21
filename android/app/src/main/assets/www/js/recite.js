/* Listening to the Quran: reciters from mp3quran.net (Rayan al-Muhaisni from archive.org), one surah file at a time (or the copy saved by js/downloads.js). data/rec/<id>.json holds
   when each ayah starts in those files, so the screen can follow the ayah being read and start from any ayah.
   The audio tafsir (data/tafsir.json, clips in tafsir/<surah>/): after the reciter reads an ayah, the reciter pauses
   and Mamosta Tahsin Doski explains it, then the next ayah is read. His isti'adha is heard only with a reciter
   who says it too; his basmala after the reciter's. Al-Fatiha's clips are in the app, the others on the website
   (or saved by js/downloads.js).
   In the Android app a native service plays (also with the screen off); on the web <audio> elements do. */
(function () {
  'use strict';
  var P = window.Pawan, Q = P.Q, $ = P.$, $$ = P.$$, esc = P.esc, icon = P.icon, kn = P.kn;
  var N = window.PawanNative, native = !!(P.hasNative() && N && N.recPlay);
  var CDN = 'https://cdn.mp3quran.net/audio/';

  P.RECITERS = [
    { id: 'raad', name: 'رەعد محەمەد کوردی', dir: 'raad-kurdi/r1/', kurd: true },
    { id: 'peshawa', name: 'پێشەوا قادر کوردی', dir: 'peshawa-kurdi/r1/', kurd: true },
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
    { id: 'abbad', name: 'فارس عباد', dir: 'fares-abbad/r1/' },
    { id: 'abkar', name: 'ئیدریس أبکر', dir: 'idrees-abkar/r1/' },
    { id: 'luhaidan', name: 'محمد اللحیدان', dir: 'muhammad-luhaidan/r1/' },
    { id: 'badr', name: 'بدر الترکی', dir: 'badr-turki/r1/' },
    { id: 'jalil', name: 'خالد الجلیل', dir: 'khalid-jalil/r1/' },
    { id: 'mousa', name: 'عبداللە الموسی', dir: 'abdullah-mousa/r1/' },
    { id: 'suwaid', name: 'أیمن رشدی سوید', url: 'https://server15.mp3quran.net/a-rushdi/Almusshaf-Al-Mo-lim/' },
    // none: surahs mp3quran has not got from him (their address goes to another reciter's file there)
    { id: 'sobhi', name: 'ئیسلام صبحی', dir: 'islam-sobhi/r1/', none: [37, 39, 40, 45, 65] },
    { id: 'rayan', name: 'ریان المحیسنی', url: 'https://archive.org/download/a0_20251030aaaaaaaaas/',
      named: 'الفاتحة|البقرة|آل عمران|النساء|المائدة|الأنعام|الأعراف|الأنفال|التوبة|يونس|هود|يوسف|الرعد|إبراهيم|الحجر|النحل|الإسراء|الكهف|مريم|طه|الأنبياء|الحج|المؤمنون|النور|الفرقان|الشعراء|النمل|القصص|العنكبوت|الروم|لقمان|السجدة|الأحزاب|سبأ|فاطر|يس|الصافات|ص|الزمر|غافر|فصلت|الشورى|الزخرف|الدخان|الجاثية|الأحقاف|محمد|الفتح|الحجرات|ق|الذاريات|الطور|النجم|القمر|الرحمن|الواقعة|الحديد|المجادلة|الحشر|الممتحنة|الصف|الجمعة|المنافقون|التغابن|الطلاق|التحريم|الملك|القلم|الحاقة|المعارج|نوح|الجن|المزمل|المدثر|القيامة|الإنسان|المرسلات|النبأ|النازعات|عبس|التكوير|الانفطار|المطففين|الانشقاق|البروج|الطارق|الأعلى|الغاشية|الفجر|البلد|الشمس|الليل|الضحى|الشرح|التين|العلق|القدر|البينة|الزلزلة|العاديات|القارعة|التكاثر|العصر|الهمزة|الفيل|قريش|الماعون|الكوثر|الكافرون|النصر|المسد|الإخلاص|الفلق|الناس' }
  ];
  /** Where a reciter's surah files are: a folder on mp3quran's CDN, or the whole address of one elsewhere. */
  P.recBase = function (r) { return r.url || CDN + r.dir; };
  /** A surah file's name in that folder: NNN.mp3, or "NNN - <its name>.mp3" (named: the 114 names, | between). */
  P.recFiles = function (r) {
    if (!r.named) return null;
    return r.files || (r.files = r.named.split('|').map(function (n, i) {
      return encodeURIComponent(('00' + (i + 1)).slice(-3) + ' - ' + n + '.mp3');
    }));
  };
  P.recFile = function (r, s) { var f = P.recFiles(r); return f ? f[s - 1] : ('00' + s).slice(-3) + '.mp3'; };
  /** Whether a reciter has a surah (a few have not all 114 on the internet). */
  P.recHas = function (r, s) { return !(r.none && r.none.indexOf(s) >= 0); };
  /** The next surah after s that the reciter has, or 0. */
  function nextOf(r, s) { while (++s <= 114) if (P.recHas(r, s)) return s; return 0; }
  P.reciter = function (id) {
    var want = id || P.settings.reciter;
    if (want === 'muhaisni') want = 'rayan';    // (5.4 to 5.6 had Muhammad al-Muhaisni in his place by mistake)
    return P.RECITERS.filter(function (r) { return r.id === want; })[0] || P.RECITERS[0];
  };

  // ---------- ayah timings ----------
  // SKIPS: parts of a file that are not of the surah (al-Fatiha in a recording made in prayer), passed over;
  // [from, 0]: from there to the end (another surah after it), where the surah ends
  var TABLE = {}, SIZES = {}, ISTI = {}, STOPS = {}, LEADS = {}, SKIPS = {}, LOADING = {};
  function loadTimes(rid) {
    if (rid in TABLE) return Promise.resolve(TABLE[rid]);
    if (!LOADING[rid]) {
      LOADING[rid] = fetch('data/rec/' + rid + '.json')
        .then(function (r) { if (!r.ok) throw new Error('rec'); return r.json(); })
        .then(function (d) { TABLE[rid] = d.t; SIZES[rid] = d.s || null; ISTI[rid] = d.i || []; STOPS[rid] = d.c || {}; LEADS[rid] = d.e || {}; SKIPS[rid] = d.x || {}; return d.t; })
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

  // ---------- the audio tafsir ----------
  var TAF = null, tafLoading = null;
  function loadTaf() {
    if (TAF) return Promise.resolve(TAF);
    return tafLoading || (tafLoading = fetch('data/tafsir.json')
      .then(function (r) { if (!r.ok) throw new Error('taf'); return r.json(); })
      .catch(function () { return { s: {} }; })
      .then(function (d) { TAF = d; return d; }));
  }
  loadTaf();
  P.tafAudio = { load: loadTaf, has: function (surah) { return !!(TAF && TAF.s[surah]); },
    by: function () { return (TAF && TAF.by) || 'مامۆستا تەحسین ئیبراهیم دۆسکی'; },
    /** The file names of a surah's clips, in the order they are heard. */
    clips: function (surah) {
      var m = TAF && TAF.s[surah]; if (!m) return [];
      var dir = 'tafsir/' + ('00' + surah).slice(-3) + '/', ext = '.' + (TAF.x || 'm4a');
      return (m.i ? ['i'] : []).concat(m.o ? ['0'] : [], m.b ? ['b'] : [], m.a).map(function (k) { return dir + k + ext; });
    },
    /** Bytes of each surah's clips (0 for a surah without), for the downloads screen. */
    sizes: function () {
      var out = []; for (var n = 1; n <= 114; n++) out.push(TAF && TAF.s[n] ? TAF.s[n].z || 1 : 0);
      return out;
    } };
  function tafOn() { return P.settings.recTaf !== false; }
  /** Save what is heard on the phone too, so it plays without internet the next time. */
  function keepOn() { return P.settings.recKeep !== false; }
  /** Where the tafsir pauses this reciter's surah file: [{at: ms, or -1 at the end of the file; ayah: the ayah
      explained, 0 for the opening; clips: [paths]}], or null when there is no tafsir for it (or no ayah timings). */
  function cuesOf(rid, surah) {
    var m = TAF && TAF.s[surah], s = startsOf(rid, surah);
    if (!m || !s || !tafOn()) return null;
    var dir = 'tafsir/' + ('00' + surah).slice(-3) + '/', ext = '.' + (TAF.x || 'm4a'), out = [];
    var stops = (STOPS[rid] || {})[surah] || {}, early = (LEADS[rid] || {})[surah] || {};
    // a cue: where it stops the reciter, its clips, the ayah each explains (0: the opening), and from where in the
    // file each is not wanted (that ayah was skipped; 0: always); pause: where he is paused, as his voice ends before
    // the stop when his pause is long ("e", tools/aligner/leads.py), and after the clips he goes on from the stop
    function cue(at, keys, ayah, lead) {
      if (keys.length) out.push({ at: at, pause: at < 0 ? at : at - Math.min(at, lead || 0), clips: keys.map(function (k) { return dir + k + ext; }),
        ayahs: keys.map(function (k) { return ayah >= 0 ? ayah : +k; }),
        past: keys.map(function (k) { return ayah >= 0 ? 0 : +k < s.length ? s[+k] : -1; }) });
    }
    if (m.i) {
      // al-Fatiha: his isti'adha after the reciter's, then his opening words (first, with a reciter who does not say it)
      var ist = (ISTI[rid] || []).indexOf(surah) >= 0;
      cue(ist ? s[0] : 0, (ist ? ['i'] : []).concat(m.o ? ['0'] : []), 0, ist ? early[0] : 0);
    } else {
      // his opening words before the reciter starts, and his basmala after the reciter's (before it, when the reciter
      // goes on from his basmala into the surah without a stop)
      var after = '0' in stops ? stops[0] : s[0];
      cue(0, (m.o ? ['0'] : []).concat(m.b && after <= 300 ? ['b'] : []), 0);
      if (m.b && after > 300) cue(after, ['b'], 0, early[0]);
    }
    // each ayah's tafsir where the next ayah starts, or where the reciter stops after it (tools/aligner/stops.py);
    // where he goes on into the next ayah without a stop (0), it waits for his next stop, with the ayahs after it
    var wait = [];
    for (var k = 1; k <= s.length; k++) {
      if (m.a.indexOf(k) >= 0) wait.push(String(k));
      if (!wait.length) continue;
      var next = k < s.length ? s[k] : -1, stop = next < 0 || !(k in stops) ? next : stops[k];
      if (stop === 0 && next >= 0) continue;
      cue(stop === 0 ? -1 : stop, wait, -1, stop === 0 ? 0 : early[k]);
      wait = [];
    }
    return out;
  }
  /** The cues still ahead when the file plays from ms (without the clips of ayahs skipped). */
  function cuesFrom(list, ms) {
    var out = [];
    (list || []).forEach(function (c) {
      if (!(c.at < 0 || c.at > ms || (ms === 0 && c.at === 0))) return;
      var keep = c.clips.map(function (x, i) { return c.past[i] === 0 || c.past[i] < 0 || c.past[i] > ms; });
      if (keep.indexOf(true) < 0) return;
      out.push({ at: c.at, pause: c.pause, clips: c.clips.filter(function (x, i) { return keep[i]; }),
        ayahs: c.ayahs.filter(function (x, i) { return keep[i]; }) });
    });
    return out;
  }

  // ---------- state shared with the screens ----------
  // taf: the ayah being explained (0 = the opening), or -1 while the reciter reads
  var st = P.recState = { active: false, playing: false, buffering: false, surah: 0, ayah: 0, rid: '', taf: -1 };
  var subs = [], startedAt = 0;
  P.onRec = function (fn) {
    subs.push(fn);
    return function () { subs = subs.filter(function (f) { return f !== fn; }); };
  };
  function emit() {
    document.body.classList.toggle('rec-on', st.active);
    subs.slice().forEach(function (f) { try { f(st); } catch (e) {} });
    paintBar();
    paintPlayer();
    if (!native) mediaInfo();
  }
  var tafMissTold = 0;
  function apply(s) {
    // the service needs a moment to start: an early "not active" is not the end
    if (!s.active && !s.failed && st.active && Date.now() - startedAt < 6000) return;
    if (s.rid && s.rid !== st.rid) { st.rid = s.rid; loadTimes(s.rid).then(emit); }
    var taf = s.active && s.taf >= 0 ? s.taf : -1;
    var a = !s.active ? 0 : taf >= 0 ? taf : ayahAt(st.rid, s.surah, s.pos);
    // until the timings are here keep the ayah asked for; a surah without timings shows none
    if (s.active && !a && taf < 0 && s.surah === st.surah && !TABLE[st.rid]) a = st.ayah;
    var changed = s.active !== st.active || s.playing !== st.playing || s.buffering !== st.buffering ||
      s.surah !== st.surah || a !== st.ayah || taf !== st.taf;
    if (s.failed && st.active && !s.active) P.toast('دەنگ نەهات. ئینتەرنێتێ بپشکنە، یان سوورەتێ بۆ بێ ئینتەرنێت دابەزینە.', 5000);
    if (s.tafMiss && s.tafMiss !== tafMissTold) {
      // a clip of the audio tafsir did not come (no internet, and not saved): once a surah
      tafMissTold = s.tafMiss;
      P.toast('تەفسیرا دەنگی نەهات: ئینتەرنێت نینە و تەفسیرا ڤێ سوورەتێ ل سەر مۆبایلێ نینە. ل پەڕا دابەزاندنێ، بەشێ «تەفسیرا دەنگی»، دابەزینە.', 7000);
    }
    st.active = s.active; st.playing = s.playing; st.buffering = s.buffering; st.surah = s.surah; st.ayah = a; st.taf = taf;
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

  // ---------- web: an <audio> element for the reciter, another for the tafsir ----------
  var au = null, tf = null, pendingMs = 0;
  // wantPlay: playing or paused, as the listener wants it; inTaf: as st.taf
  var cues = [], inTaf = -1, clipQ = [], ayahQ = [], endAfterTaf = false, wantPlay = false, watchTimer = null, resumeAt = -1;
  function webUpd() {
    if (!au || !au.getAttribute('src')) return; // stopped
    var el = inTaf >= 0 ? tf : au;
    apply({ active: true, playing: wantPlay, buffering: wantPlay && (el.readyState < 3 || el.paused), surah: st.surah,
      pos: au.currentTime * 1000, rid: st.rid, taf: inTaf });
  }
  function playEl(el) { var pr = el.play(); if (pr && pr.catch) pr.catch(function () {}); }
  function audio() {
    if (au) return au;
    au = new Audio(); au.preload = 'auto';
    au.addEventListener('loadedmetadata', function () { if (pendingMs) { au.currentTime = pendingMs / 1000; pendingMs = 0; } });
    ['timeupdate', 'playing', 'waiting', 'seeked'].forEach(function (e) { au.addEventListener(e, webUpd); });
    // paused from outside (headphones out, the phone's controls): follow it
    au.addEventListener('pause', function () { if (inTaf < 0 && !au.ended && au.getAttribute('src')) wantPlay = false; webUpd(); });
    au.addEventListener('play', function () { if (inTaf < 0) wantPlay = true; });
    au.addEventListener('ended', fileEnded);
    au.addEventListener('error', function () {
      if (!au.getAttribute('src')) return;
      P.toast('دەنگ نەهات. ئینتەرنێتێ بپشکنە، یان سوورەتێ بۆ بێ ئینتەرنێت دابەزینە.', 5000); P.rec.stop();
    });
    return au;
  }
  // the surah is over (its file ended, or what follows in it is not of the surah): the last tafsir, then the next
  function fileEnded() {
    if (cues[0] && cues[0].at < 0) { endAfterTaf = true; startCue(); return; }
    surahEnded();
  }
  function surahEnded() {
    var nx = nextOf(P.reciter(st.rid), st.surah);
    if (P.settings.recAuto !== false && nx) P.rec.play(nx, 1); else P.rec.stop();
  }
  function tafAudio() {
    if (tf) return tf;
    tf = new Audio(); tf.preload = 'auto';
    ['playing', 'waiting', 'timeupdate'].forEach(function (e) { tf.addEventListener(e, webUpd); });
    tf.addEventListener('pause', function () { if (inTaf >= 0 && !tf.ended && tf.getAttribute('src')) wantPlay = false; webUpd(); });
    tf.addEventListener('play', function () { if (inTaf >= 0) wantPlay = true; });
    tf.addEventListener('ended', function () { if (inTaf >= 0) nextClip(); });
    tf.addEventListener('error', function () {
      if (!(inTaf >= 0 && tf.getAttribute('src'))) return;
      if (!navigator.onLine) apply({ active: true, playing: wantPlay, buffering: false, surah: st.surah, pos: au.currentTime * 1000, rid: st.rid, taf: inTaf, tafMiss: st.surah });
      nextClip();
    });
    return tf;
  }
  /** Fetches a clip before it is wanted, so it plays at once then (the service worker keeps it). */
  var fetched = '';
  function prefetch(url) {
    if (!url || url === fetched) return;
    fetched = url;
    try { fetch(url).then(function (r) { return r.blob(); }).catch(function () {}); } catch (e) {}
  }
  function quietTaf() { if (tf) { tf.pause(); tf.removeAttribute('src'); } }
  /** Pauses the reciter where the next cue is and plays its clips. */
  function startCue() {
    var c = cues.shift(); if (!c) return;
    inTaf = c.ayahs[0]; clipQ = c.clips.slice(); ayahQ = c.ayahs.slice();
    resumeAt = c.pause >= 0 && c.pause < c.at ? c.at : -1;
    au.pause();
    nextClip();
  }
  function nextClip() {
    var c = clipQ.shift(), a = ayahQ.shift();
    if (!c) { endTaf(); return; }
    if (a !== undefined) inTaf = a; // the ayahs the reciter went on through are explained one after the other
    var t = tafAudio(); t.muted = false; t.src = c;
    if (wantPlay) playEl(t);
    prefetch(clipQ[0]);
    webUpd();
  }
  function endTaf() {
    inTaf = -1; clipQ = []; ayahQ = [];
    quietTaf();
    if (endAfterTaf) { endAfterTaf = false; surahEnded(); return; }
    // on from his stop (the rest of his pause would only keep the listener waiting), and past a part that is not of
    // the surah (the opening was before one)
    var p = au.currentTime * 1000, to = pastSkip(resumeAt > p ? resumeAt : p);
    resumeAt = -1;
    if (to !== p) au.currentTime = to / 1000;
    if (wantPlay) playEl(au);
    webUpd();
  }
  /** Where the reciter goes on from ms: past the skip it is in, if any. */
  function pastSkip(ms) {
    var sk = (SKIPS[st.rid] || {})[st.surah] || [];
    for (var i = 0; i < sk.length; i++) if (ms >= sk[i][0] - 30 && ms < sk[i][1] - 200) return sk[i][1];
    return ms;
  }
  // the reciter's position is watched closely near a cue, so it stops between the two ayahs (and near a skip)
  function watch() {
    clearTimeout(watchTimer); watchTimer = null;
    var sk = (SKIPS[st.rid] || {})[st.surah] || [];
    if (!au || !au.getAttribute('src') || !(cues.length || sk.length)) return;
    var c = cues[0], pos = au.currentTime * 1000, wait = 250;
    if (inTaf < 0 && !au.paused) {
      var next = c && c.at >= 0 ? c.pause : Infinity, to = pastSkip(pos);
      for (var j = 0; j < sk.length; j++) if (sk[j][1] <= sk[j][0] && pos >= sk[j][0] - 30) { fileEnded(); return; } // [from, 0]: the rest is not of it
      if (to !== pos) { au.currentTime = to / 1000; watchTimer = setTimeout(watch, 250); return; }
      for (var i = 0; i < sk.length; i++) if (sk[i][0] > pos) next = Math.min(next, sk[i][0]);
      if (c && (c.at < 0 ? au.duration * 1000 : c.pause) - pos < 30000) prefetch(c.clips[0]);
      if (c && c.at >= 0 && pos >= c.pause - 30) startCue();
      else if (next < Infinity) wait = Math.max(20, Math.min(250, (next - pos - 60) / (au.playbackRate || 1)));
    }
    watchTimer = setTimeout(watch, wait);
  }
  function setCues(list, ms) {
    cues = cuesFrom(list, ms);
    if (cues[0] && cues[0].at === 0 && ms === 0 && inTaf < 0) startCue(); // the opening comes before the reciter
    watch();
  }
  function webSeek(ms) {
    var a = audio();
    if (inTaf >= 0 || endAfterTaf) { inTaf = -1; clipQ = []; ayahQ = []; endAfterTaf = false; quietTaf(); }
    if (a.readyState >= 1) a.currentTime = pastSkip(ms) / 1000; else pendingMs = pastSkip(ms);
    setCues(cuesOf(st.rid, st.surah), ms);
    if (inTaf < 0 && wantPlay) playEl(a);
    webUpd();
  }

  // ---------- commands ----------
  P.rec = {
    /** Plays a surah from an ayah with the chosen reciter. */
    play: function (surah, ayah) {
      surah = Math.max(1, Math.min(114, surah)); ayah = ayah || 1;
      var r = P.reciter();
      if (!P.recHas(r, surah)) {
        P.toast('سوورەتا ' + (Q.index ? Q.plainName(surah) : surah) + ' ب دەنگێ ' + r.name + ' نینە. قارئەکێ دی هەلبژێرە.', 5000);
        return;
      }
      startedAt = Date.now();
      st.active = true; st.playing = true; st.buffering = true; st.surah = surah; st.ayah = ayah; st.rid = r.id;
      emit();
      if (!Q.index) Q.loadIndex().then(emit);
      var url = P.recBase(r), ms = msOf(r.id, surah, ayah);
      if (native) {
        Promise.all([loadTimes(r.id), Q.loadIndex(), loadTaf()]).then(function () {
          // the service finds the tafsir's pauses itself (the same data/ files), also for the next surahs
          N.recPlay(JSON.stringify({ base: url, files: P.recFiles(r), rid: r.id, name: r.name, surah: surah, ms: msOf(r.id, surah, ayah) || 0,
            auto: P.settings.recAuto !== false, names: Q.index.surahs.map(function (x) { return Q.plainName(x.n); }),
            taf: tafOn(), by: P.tafAudio.by(), keep: keepOn() && !!(P.dl && P.dl.supported) }));
          poll(true);
          tafNote(r.id, surah);
        });
      } else {
        // the phone only lets a tap start sound, so this starts now and finds the ayah afterwards
        var a = audio();
        quietTaf(); inTaf = -1; clipQ = []; ayahQ = []; endAfterTaf = false; cues = []; wantPlay = true;
        pendingMs = ms || 0;
        // a surah saved for offline listening is answered by sw.js from the browser's storage
        a.src = url + P.recFile(r, surah) + (P.dl && P.dl.isSaved(r.id, surah) ? '?saved=1' : '');
        playEl(a);
        if (TAF && TAF.s[surah] && tafOn()) {
          // Safari lets an <audio> make sound only after a tap started it: start the tafsir's one now, silently
          var t = tafAudio(); t.muted = true; t.src = P.tafAudio.clips(surah)[0];
          var pr = t.play();
          if (pr && pr.then) pr.then(function () { if (inTaf < 0) quietTaf(); t.muted = false; }, function () { t.muted = false; });
        }
        Promise.all([loadTimes(r.id), loadTaf()]).then(function () {
          if (st.surah !== surah || st.rid !== r.id || !au.getAttribute('src')) return;
          var m = msOf(r.id, surah, ayah) || 0;
          if (ms === null && m) webSeek(m); else setCues(cuesOf(r.id, surah), m);
          tafNote(r.id, surah);
          // saved quietly while it is heard (the tafsir too, when it plays with this reciter)
          if (keepOn() && P.dl && P.dl.keep) {
            P.dl.keep(r.id, surah);
            if (surah > 1 && cuesOf(r.id, surah)) P.dl.keep('taf', surah);
          }
        });
      }
      if (ayah > 1 && TABLE[r.id] && !startsOf(r.id, surah)) P.toast('ل ڤێ سوورەتێ ژ دەستپێکێ دهێتە خواندن', 3500);
    },
    toggle: function () {
      if (!st.active) return;
      st.playing = !st.playing; emit();
      if (native) N.recCmd('toggle', 0);
      else if (au) {
        wantPlay = st.playing;
        var el = inTaf >= 0 ? tafAudio() : au;
        if (wantPlay) playEl(el); else el.pause();
        webUpd();
      }
    },
    pause: function () { if (st.active && st.playing) P.rec.toggle(); },
    stop: function () {
      if (native) N.recCmd('stop', 0);
      else if (au) {
        wantPlay = false; inTaf = -1; clipQ = []; ayahQ = []; cues = []; endAfterTaf = false; clearTimeout(watchTimer);
        quietTaf();
        au.pause(); au.removeAttribute('src'); au.load();
      }
      st.active = false; st.playing = false; st.buffering = false; st.ayah = 0; st.taf = -1;
      poll(false); emit();
    },
    /** Next (+1) or previous (-1) ayah. */
    step: function (d) {
      if (!st.active) return;
      var s = startsOf(st.rid, st.surah), a = st.ayah + d;
      if (st.taf >= 0 && s) {
        // during the tafsir of an ayah: back reads that ayah again, on goes to the next one (from the opening: ayah 1)
        if (st.taf === 0 && d < 0) { P.rec.seek(0); return; }
        a = d > 0 ? st.taf + 1 : st.taf;
        if (a > s.length) { if (nextOf(P.reciter(st.rid), st.surah)) P.rec.play(nextOf(P.reciter(st.rid), st.surah), 1); return; }
        st.ayah = a; st.taf = -1; emit();
        P.rec.seek(s[a - 1]);
        return;
      }
      if (!s || a > s.length) { var nx = nextOf(P.reciter(st.rid), st.surah); if (d > 0 && nx) P.rec.play(nx, 1); else if (!s) P.rec.seek(0); return; }
      if (a < 1) { if (st.surah > 1 && startsOf(st.rid, st.surah - 1)) P.rec.play(st.surah - 1, startsOf(st.rid, st.surah - 1).length); else P.rec.seek(0); return; }
      P.rec.go(a);
    },
    /** Reads from an ayah of the surah being read (when the reciter has its timings). */
    go: function (a) {
      var s = startsOf(st.rid, st.surah);
      if (!st.active || !s) return;
      a = Math.max(1, Math.min(s.length, a));
      st.ayah = a; st.taf = -1; emit();
      // with the tafsir, ayah 1 starts after the opening
      P.rec.seek(a === 1 && !cuesOf(st.rid, st.surah) ? 0 : s[a - 1]);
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
    function card(r) {
      var n = P.dl && P.dl.count(r.id);
      return '<button type="button" class="rcard" data-r="' + r.id + '" aria-pressed="' + (r.id === cur) + '">' +
        '<span class="rav" aria-hidden="true">' + esc(r.name.charAt(0)) + '</span>' +
        '<span class="rnm">' + esc(r.name) + (n ? '<small>' + icon('download') + kn(n) + ' سوورەت ل دەڤ تە</small>' :
          r.none ? '<small>' + kn(114 - r.none.length) + ' سوورەت</small>' : '') +
        '</span></button>';
    }
    var kurd = P.RECITERS.filter(function (r) { return r.kurd; }), other = P.RECITERS.filter(function (r) { return !r.kurd; });
    P.openSheet('<h3>' + icon('listen') + ' قارئێ هەلبژێرە</h3>' +
      '<div class="rec-opts">' + tafRow() + keepRow() + '</div>' +
      '<p class="rec-group">قارئێن کورد</p><div class="rec-grid">' + kurd.map(card).join('') + '</div>' +
      '<p class="rec-group">قارئێن دی</p><div class="rec-grid">' + other.map(card).join('') + '</div>' +
      '<p class="note small">دەنگ ژ ئینتەرنێتێ دهێت (mp3quran.net و archive.org)، یان ژ سوورەتێن تە دابەزاندین.</p>' +
      (P.dl && P.dl.supported && !/^#\/downloads/.test(location.hash) ?
        '<a class="act" href="#/downloads">' + icon('download') + '<span class="spacer">دابەزاندن بۆ گوهداریکرنا بێ ئینتەرنێت</span>' + icon('chev') + '</a>' : ''), function (sh) {
      var on = $('.rcard[aria-pressed="true"]', sh);
      if (on && on.scrollIntoView) on.scrollIntoView({ block: 'center' });
      sh.onclick = function (e) {
        if (e.target.closest('a[href]')) { P.closeSheet(); return; }
        if (tafClick(e, sh)) return;
        var b = e.target.closest('[data-r]'); if (!b) return;
        var changed = b.dataset.r !== P.settings.reciter;
        $$('.rcard', sh).forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
        P.setSetting('reciter', b.dataset.r); P.save('recPicked', true);
        if (changed) P.toast('قارئ: ' + P.reciter(b.dataset.r).name, 2000);
        // a moment to see the choice marked
        setTimeout(function () {
          P.closeSheet();
          if (changed) P.rec.reciterChanged();
          if (done) done();
        }, 180);
      };
    });
  };

  /** An on/off switch, the whole row to tap: the audio tafsir, and saving what is heard. */
  function swRow(attr, on, ic, title, sub) {
    return '<button type="button" class="sw-row" role="switch" ' + attr + ' aria-checked="' + on + '">' + icon(ic) +
      '<span><b>' + title + '</b><small>' + sub + '</small></span>' +
      '<em class="sw-st" aria-hidden="true"></em><i class="sw" aria-hidden="true"></i></button>';
  }
  function tafRow() {
    return swRow('data-taf', tafOn(), 'book', 'تەفسیرا دەنگی', 'ل دیڤ هەر ئایەتەکێ: ' + esc(P.tafAudio.by()));
  }
  function keepRow() {
    if (!(P.dl && P.dl.supported)) return '';
    return swRow('data-keep', keepOn(), 'download', 'پاراستن بۆ بێ ئینتەرنێت', 'سوورەتا گوهداری دکەی، دا جارا دی بێ ئینتەرنێت ژی بهێت');
  }
  function tafClick(e, box) {
    var k = e.target.closest('[data-keep]');
    if (k) {
      var kon = !keepOn();
      $$('[data-keep]', box).forEach(function (x) { x.setAttribute('aria-checked', kon); });
      P.setSetting('recKeep', kon);
      return true;
    }
    var b = e.target.closest('[data-taf]'); if (!b) return false;
    var on = !tafOn();
    $$('[data-taf]').forEach(function (x) { x.setAttribute('aria-checked', on); });
    P.setSetting('recTaf', on);
    P.toast(on ? 'تەفسیرا دەنگی هلکری' : 'تەفسیرا دەنگی تەمراندی: تنێ قورئان', 2000);
    // turned off during an explanation: on with the next ayah
    if (st.active && P.tafAudio.has(st.surah)) P.rec.play(st.surah, st.taf > 0 ? Math.min(st.taf + 1, Q.info(st.surah).c) : st.ayah || 1);
    if (on && st.active) tafNote(st.rid, st.surah);
    return true;
  }
  P.tafRow = function () { return tafRow() + keepRow(); }; P.tafClick = tafClick;
  /** Says why the tafsir is not heard with this reciter, when the surah has one. */
  function tafNote(rid, surah) {
    if (TAF && TAF.s[surah] && tafOn() && !startsOf(rid, surah)) {
      P.toast('ئەڤ قارئە دەمێن ئایەتان نینن، لەو تەفسیرا دەنگی ل گەل نائێت. قارئەکێ دی هەلبژێرە.', 5000);
    }
  }

  /** What is heard before the first ayah: his opening words, or (only) his basmala. */
  function openingName(surah) {
    var m = TAF && TAF.s[surah];
    return m && !m.o && m.b ? 'بسم الله الرحمن الرحیم' : 'پێشەکی';
  }

  // ---------- a player bar on every screen ----------
  var bar = document.createElement('div');
  bar.className = 'rec-bar'; bar.hidden = true;
  bar.innerHTML = '<i class="rb-grip" aria-hidden="true"></i><i class="rb-prog" aria-hidden="true"><i></i></i>' +
    '<button class="rb-play" type="button" aria-label="خواندن / راوەستان"></button>' +
    '<button class="rb-info" type="button"><b></b><small></small></button>' +
    '<button class="rb-taf" type="button" aria-label="تەفسیرا دەنگی" hidden>تەفسیر</button>' +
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
    $('.rb-info b', bar).textContent = Q.plainName(st.surah) +
      (st.taf === 0 ? ' – ' + openingName(st.surah) : st.taf > 0 ? ' – تەفسیرا ئایەتا ' + kn(st.taf) : st.ayah ? ' – ئایەتا ' + kn(st.ayah) : '');
    $('.rb-info small', bar).textContent = st.taf >= 0 ? P.tafAudio.by() : P.reciter(st.rid).name;
    bar.classList.toggle('taf', st.taf >= 0);
    // with or without the tafsir, for a surah that has one
    var tb = $('.rb-taf', bar);
    tb.hidden = !P.tafAudio.has(st.surah);
    tb.setAttribute('aria-pressed', tafOn());
    var c = Q.info(st.surah).c, a = st.taf >= 0 ? st.taf : st.ayah;
    $('.rb-prog i', bar).style.width = (a > 0 && startsOf(st.rid, st.surah) ? Math.round(a / c * 1000) / 10 : 0) + '%';
  }
  $('.rb-play', bar).addEventListener('click', function () { P.rec.toggle(); });
  $('.rb-prev', bar).addEventListener('click', function () { P.rec.step(-1); });
  $('.rb-next', bar).addEventListener('click', function () { P.rec.step(1); });
  $('.rb-x', bar).addEventListener('click', function () { P.rec.stop(); });
  $('.rb-taf', bar).addEventListener('click', function () {
    var on = !tafOn();
    P.setSetting('recTaf', on);
    $$('[data-taf]').forEach(function (x) { x.setAttribute('aria-checked', on); });
    P.toast(on ? 'تەفسیرا دەنگی ل دیڤ هەر ئایەتەکێ' : 'بێ تەفسیر: تنێ قورئان', 2500);
    // turned off during an explanation: on with the next ayah
    if (st.active) P.rec.play(st.surah, st.taf > 0 ? Math.min(st.taf + 1, Q.info(st.surah).c) : st.ayah || 1);
    if (on) tafNote(st.rid, st.surah);
    paintBar();
  });
  $('.rb-info', bar).addEventListener('click', function () { P.playerSheet(); });
  // the grip and the bar's empty space open the player too
  bar.addEventListener('click', function (e) { if (!e.target.closest('button')) P.playerSheet(); });

  // ---------- pull the bar up like a curtain: the player rises with the finger ----------
  (function () {
    var sh = $('#sheet'), bd = $('#sheetBackdrop');
    var x0 = 0, y0 = 0, t0 = 0, pull = 0, h = 1, maybe = false, on = false, ate = false;
    bar.addEventListener('touchstart', function (e) {
      maybe = on = ate = false;
      if (e.touches.length !== 1 || !st.active) return;
      var t = e.touches[0];
      x0 = t.clientX; y0 = t.clientY; t0 = Date.now(); pull = 0; maybe = true;
    }, { passive: true });
    bar.addEventListener('touchmove', function (e) {
      if (!maybe) return;
      var t = e.touches[0], d = y0 - t.clientY, dx = Math.abs(t.clientX - x0);
      if (!on) {
        if (dx > 10 && dx > Math.abs(d)) { maybe = false; return; }   // sideways: not a pull
        if (d < -10) { maybe = false; return; }                        // downwards: not a pull
        if (d < 8) return;
        P.playerSheet();
        if (sh.hidden || !$('.np', sh)) { maybe = false; return; }
        on = ate = true;
        h = Math.max(1, sh.offsetHeight);
        sh.classList.add('drag'); bd.style.transition = 'none';
        y0 -= 8; t0 = Date.now(); d = y0 - t.clientY;
      }
      pull = Math.max(0, Math.min(h, d));
      sh.style.transform = 'translateY(' + (h - pull) + 'px)';
      bd.style.opacity = String(pull / h);
      if (e.cancelable) e.preventDefault();
    }, { passive: false });
    function end() {
      maybe = false;
      if (!on) return;
      on = false;
      var fast = pull / Math.max(1, Date.now() - t0) > 0.4 && pull > 30;
      sh.classList.remove('drag'); bd.style.transition = '';
      if (pull > h * 0.25 || fast) { sh.style.transform = ''; bd.style.opacity = ''; }   // up it goes
      else P.closeSheet();                                                               // back down
    }
    bar.addEventListener('touchend', end);
    bar.addEventListener('touchcancel', end);
    // a pull is not a tap on the button under the finger
    bar.addEventListener('click', function (e) {
      if (ate) { ate = false; e.stopPropagation(); e.preventDefault(); }
    }, true);
  })();

  // ---------- the player, opened from the bar ----------
  var np = null, dragging = false;
  function whereText() {
    var c = Q.info(st.surah).c;
    if (st.taf === 0) return openingName(st.surah);
    if (st.taf > 0) return 'تەفسیرا ئایەتا ' + kn(st.taf);
    return st.ayah && startsOf(st.rid, st.surah) ? 'ئایەتا ' + kn(st.ayah) + ' ژ ' + kn(c) : kn(c) + ' ئایەت';
  }
  P.playerSheet = function () {
    if (!st.active || !Q.index) return;
    P.openSheet('<div class="np"><div class="np-card">' +
      '<div class="np-art" aria-hidden="true"><span class="np-num"></span></div>' +
      '<b class="np-surah"></b><span class="np-where"></span><small class="np-by"></small>' +
      '<div class="np-range"><input class="np-seek" type="range" min="1" step="1" aria-label="ئایەت">' +
      '<div class="np-ends"><span>١</span><span class="np-all"></span></div></div>' +
      '<div class="np-ctl"><button class="np-prev" type="button" aria-label="ئایەتا بەری">' + icon('sk-r') + '</button>' +
      '<button class="np-play" type="button" aria-label="خواندن / راوەستان"></button>' +
      '<button class="np-next" type="button" aria-label="ئایەتا پشتی">' + icon('sk-l') + '</button></div></div>' +
      '<button class="np-row np-rec" type="button">' + icon('listen') + '<span><small>قارئ</small><b></b></span><em>گوهۆڕین</em></button>' +
      '<div class="np-taf">' + tafRow() + '<p class="np-warn" hidden>ئەڤ قارئە دەمێن ئایەتان نینن، لەو تەفسیرا دەنگی ل گەل نائێت. قارئەکێ دی هەلبژێرە.</p></div>' +
      keepRow() +
      '<div class="np-foot"><button class="btn np-go" type="button">' + icon('quran') + 'سوورەتێ ڤەکە</button>' +
      '<button class="btn np-stop" type="button">' + icon('stop') + 'راوەستاندن</button></div></div>', function (sh) {
      np = sh; shownPlay = '';
      var seek = $('.np-seek', sh);
      seek.addEventListener('input', function () {
        dragging = true;
        $('.np-where', sh).textContent = 'ئایەتا ' + kn(+seek.value) + ' ژ ' + kn(Q.info(st.surah).c);
        fill(seek);
      });
      seek.addEventListener('change', function () { dragging = false; P.rec.go(+seek.value); });
      sh.onclick = function (e) {
        if (tafClick(e, sh)) { paintPlayer(); return; }
        var b = e.target.closest('button'); if (!b) return;
        if (b.classList.contains('np-play')) P.rec.toggle();
        else if (b.classList.contains('np-prev')) P.rec.step(-1);
        else if (b.classList.contains('np-next')) P.rec.step(1);
        else if (b.classList.contains('np-rec')) P.reciterSheet(function () { P.playerSheet(); });
        else if (b.classList.contains('np-go')) {
          P.closeSheet();
          location.hash = '#/surah/' + st.surah + (st.ayah > 1 ? '?a=' + (st.taf > 0 ? st.taf : st.ayah) : '');
        } else if (b.classList.contains('np-stop')) { P.closeSheet(); P.rec.stop(); }
      };
      paintPlayer();
    });
  };
  function fill(seek) {
    var p = seek.max > 1 ? (seek.value - 1) / (seek.max - 1) * 100 : 0;
    seek.style.setProperty('--p', p + '%');
  }
  var shownPlay = '';
  function paintPlayer() {
    if (!np) return;
    if (!document.body.contains(np) || !$('.np', np)) { np = null; return; }
    if (!st.active) { P.closeSheet(); np = null; return; }
    if (!Q.index) return;
    var s = startsOf(st.rid, st.surah), taf = st.taf >= 0;
    $('.np-card', np).classList.toggle('taf', taf);
    $('.np-num', np).textContent = kn(st.surah);
    $('.np-surah', np).textContent = 'سوورەتا ' + Q.plainName(st.surah);
    if (!dragging) $('.np-where', np).textContent = whereText();
    $('.np-by', np).textContent = taf ? P.tafAudio.by() : P.reciter(st.rid).name;
    var key = [st.playing, st.buffering].join();
    if (key !== shownPlay) {
      shownPlay = key;
      $('.np-play', np).innerHTML = st.playing && st.buffering ? '<i class="spin"></i>' : icon(st.playing ? 'pause' : 'play');
    }
    var seek = $('.np-seek', np);
    $('.np-range', np).hidden = !s;
    if (s && !dragging) {
      seek.max = s.length; seek.value = Math.max(1, taf ? st.taf || 1 : st.ayah || 1);
      $('.np-all', np).textContent = kn(s.length);
      fill(seek);
    }
    $('.np-rec b', np).textContent = P.reciter().name;
    $('.np-taf', np).hidden = !P.tafAudio.has(st.surah);
    $('.np-warn', np).hidden = !(tafOn() && !s);
    var m = /^#\/surah\/(\d+)/.exec(location.hash);
    $('.np-go', np).hidden = !!(m && +m[1] === st.surah);
  }

  // ---------- web: the phone's lock screen and media controls ----------
  var metaKey = '', handlers = false;
  function mediaInfo() {
    var ms = navigator.mediaSession;
    if (!ms || typeof MediaMetadata === 'undefined') return;
    try {
      if (!handlers) {
        handlers = true;
        ms.setActionHandler('play', function () { if (!st.playing) P.rec.toggle(); });
        ms.setActionHandler('pause', function () { if (st.playing) P.rec.toggle(); });
        ms.setActionHandler('previoustrack', function () { P.rec.step(-1); });
        ms.setActionHandler('nexttrack', function () { P.rec.step(1); });
        try { ms.setActionHandler('stop', function () { P.rec.stop(); }); } catch (e) {}
      }
      if (!st.active || !Q.index) {
        if (metaKey) { metaKey = ''; ms.metadata = null; ms.playbackState = 'none'; }
        return;
      }
      ms.playbackState = st.playing ? 'playing' : 'paused';
      var title = 'سوورەتا ' + Q.plainName(st.surah) + ' – ' + whereText(),
        artist = st.taf >= 0 ? P.tafAudio.by() : P.reciter(st.rid).name;
      if (title + artist === metaKey) return;
      metaKey = title + artist;
      var at = function (f, z) { return { src: new URL('icons/' + f, location.href).href, sizes: z, type: 'image/png' }; };
      ms.metadata = new MediaMetadata({ title: title, artist: artist, album: 'پاوان',
        artwork: [at('icon-192.png', '192x192'), at('icon-512.png', '512x512')] });
    } catch (e) {}
  }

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
