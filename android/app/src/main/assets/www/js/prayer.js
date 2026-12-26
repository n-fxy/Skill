/* Prayer times (astronomical calculation, works offline) and Qibla direction. */
(function () {
  'use strict';
  var P = window.Pawan;
  var D = Math.PI / 180;
  var sin = function (d) { return Math.sin(d * D); };
  var cos = function (d) { return Math.cos(d * D); };
  var tan = function (d) { return Math.tan(d * D); };
  var asin = function (x) { return Math.asin(x) / D; };
  var acos = function (x) { return Math.acos(x) / D; };
  var atan2 = function (y, x) { return Math.atan2(y, x) / D; };
  var acot = function (x) { return Math.atan(1 / x) / D; };
  var fix = function (a, b) { a = a - b * Math.floor(a / b); return a < 0 ? a + b : a; };

  // name: Kurdish label; fajr/isha: sun angle below horizon, or isha in minutes after maghrib;
  // off: minutes added to each time (the safety margins mosques add)
  P.METHODS = {
    // the times of the mosques in Zakho and Duhok (checked against the timetable used there, 3 Dec 2026):
    // MWL angles, then dhuhr and asr 8 minutes later, maghrib 5 later, sunrise and fajr 3 earlier, isha 2 earlier
    KRD:     { name: 'وەک مزگەفتێن کوردستانێ (زاخۆ، دهۆک)', fajr: 18, isha: 17,
               off: { fajr: -3, sunrise: -3, dhuhr: 8, asr: 8, maghrib: 5, isha: -2 } },
    MWL:     { name: 'ڕابطەیا جیهانا ئیسلامی (MWL)', fajr: 18, isha: 17 },
    Egypt:   { name: 'دەزگەهێ میسری', fajr: 19.5, isha: 17.5 },
    Karachi: { name: 'زانکۆیا کەراچی', fajr: 18, isha: 18 },
    Makkah:  { name: 'ئوم ئەلقورا (مەککە)', fajr: 18.5, ishaMin: 90 },
    ISNA:    { name: 'ئەمریکا یا باکوور (ISNA)', fajr: 15, isha: 15 },
    Tehran:  { name: 'زانکۆیا تاران', fajr: 17.7, isha: 14, maghrib: 4.5 }
  };

  P.CITIES = [
    ['duhok', 'دهۆک', 36.8669, 42.9503], ['zakho', 'زاخۆ', 37.1436, 42.6819], ['amedi', 'ئامێدی', 37.0925, 43.4878],
    ['akre', 'ئاکرێ', 36.7414, 43.8931], ['semel', 'سێمێل', 36.8583, 42.8456], ['erbil', 'هەولێر', 36.1911, 44.0092],
    ['soran', 'سۆران', 36.6528, 44.5436], ['koya', 'کۆیە', 36.0828, 44.6286], ['ranya', 'ڕانیە', 36.2551, 44.8826],
    ['sulaymaniyah', 'سلێمانی', 35.5613, 45.43], ['halabja', 'هەلەبجە', 35.1778, 45.9861], ['kirkuk', 'کەرکووک', 35.4681, 44.3922],
    ['mosul', 'مووسل', 36.34, 43.13], ['qamishli', 'قامشلۆ', 37.0522, 41.2264], ['hasakah', 'حەسەکە', 36.5024, 40.7477],
    ['kobani', 'کۆبانی', 36.8906, 38.3533], ['afrin', 'عەفرین', 36.5119, 36.8656], ['diyarbakir', 'ئامەد', 37.9144, 40.2306],
    ['mardin', 'مێردین', 37.3212, 40.7245], ['van', 'وان', 38.5012, 43.3729], ['hakkari', 'جۆلەمێرگ', 37.5744, 43.7408],
    ['urmia', 'ورمێ', 37.5527, 45.0761], ['mahabad', 'مەهاباد', 36.7631, 45.7222], ['sanandaj', 'سنە', 35.3219, 46.9862],
    ['kermanshah', 'کرماشان', 34.3142, 47.065], ['baghdad', 'بەغدا', 33.3152, 44.3661]
  ];

  P.PRAYERS = [
    { key: 'fajr', name: 'سپێدە', icon: 'dawn' },
    { key: 'sunrise', name: 'رۆژهەلات', icon: 'sunrise' },
    { key: 'dhuhr', name: 'نیڤرۆ', icon: 'sun' },
    { key: 'asr', name: 'ئێڤار', icon: 'sun' },
    { key: 'maghrib', name: 'مەغرەب', icon: 'sunset' },
    { key: 'isha', name: 'عیشا', icon: 'moon' }
  ];

  function julian(y, m, d) {
    if (m <= 2) { y -= 1; m += 12; }
    var A = Math.floor(y / 100), B = 2 - A + Math.floor(A / 4);
    return Math.floor(365.25 * (y + 4716)) + Math.floor(30.6001 * (m + 1)) + d + B - 1524.5;
  }
  function sunPos(jd) {
    var n = jd - 2451545.0;
    var g = fix(357.529 + 0.98560028 * n, 360);
    var q = fix(280.459 + 0.98564736 * n, 360);
    var L = fix(q + 1.915 * sin(g) + 0.020 * sin(2 * g), 360);
    var e = 23.439 - 0.00000036 * n;
    var ra = atan2(cos(e) * sin(L), cos(L)) / 15;
    return { decl: asin(sin(e) * sin(L)), eqt: q / 15 - fix(ra, 24) };
  }

  /** Times for a calendar day at lat/lng, as Date objects in the phone's own time zone. */
  P.prayerTimes = function (date, lat, lng, methodKey, asrKey, adj) {
    var m = P.METHODS[methodKey] || P.METHODS.KRD;
    var y = date.getFullYear(), mo = date.getMonth() + 1, d = date.getDate();
    var jd = julian(y, mo, d) - lng / (15 * 24);
    var noon = function (t) { return fix(12 - sunPos(jd + t).eqt, 24); };
    var angleTime = function (angle, t, before) {
      var decl = sunPos(jd + t).decl;
      var v = acos((-sin(angle) - sin(decl) * sin(lat)) / (cos(decl) * cos(lat))) / 15;
      return noon(t) + (before ? -v : v);
    };
    var asrTime = function (factor, t) {
      var decl = sunPos(jd + t).decl;
      return angleTime(-acot(factor + tan(Math.abs(lat - decl))), t);
    };
    // two passes: refine each time using the previous estimate
    var t = { fajr: 5, sunrise: 6, dhuhr: 12, asr: 13, sunset: 18, maghrib: 18, isha: 18 };
    for (var i = 0; i < 2; i++) {
      var f = function (h) { return h / 24; };
      t = {
        fajr: angleTime(m.fajr, f(t.fajr), true),
        sunrise: angleTime(0.833, f(t.sunrise), true),
        dhuhr: noon(f(t.dhuhr)),
        asr: asrTime(asrKey === 'hanafi' ? 2 : 1, f(t.asr)),
        sunset: angleTime(0.833, f(t.sunset)),
        maghrib: m.maghrib ? angleTime(m.maghrib, f(t.maghrib)) : angleTime(0.833, f(t.sunset)),
        isha: m.ishaMin ? 0 : angleTime(m.isha, f(t.isha))
      };
    }
    if (m.ishaMin) t.isha = t.maghrib + m.ishaMin / 60;
    var base = Date.UTC(y, mo - 1, d);
    var out = {};
    P.PRAYERS.forEach(function (p) {
      var hours = t[p.key] - lng / 15 + (((adj && adj[p.key]) || 0) + ((m.off && m.off[p.key]) || 0)) / 60;
      var ms = base + Math.round(hours * 60) * 60000; // nearest minute, like common timetables
      out[p.key] = new Date(ms);
    });
    return out;
  };

  P.todayTimes = function (date) {
    var s = P.settings;
    return P.prayerTimes(date || new Date(), s.lat, s.lng, s.method, s.asr, s.adj);
  };

  /** Next prayer from now (sunrise is skipped). Looks into tomorrow after isha. */
  P.nextPrayer = function (now) {
    now = now || new Date();
    var today = P.todayTimes(now);
    for (var i = 0; i < P.PRAYERS.length; i++) {
      var p = P.PRAYERS[i];
      if (p.key !== 'sunrise' && today[p.key] > now) return { p: p, at: today[p.key], times: today };
    }
    var tm = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 12);
    var tomorrow = P.todayTimes(tm);
    return { p: P.PRAYERS[0], at: tomorrow.fajr, times: tomorrow };
  };

  // ---------- Qibla ----------
  var KAABA = [21.4225, 39.8262];
  P.qiblaBearing = function (lat, lng) {
    var dl = KAABA[1] - lng;
    return fix(atan2(sin(dl), cos(lat) * tan(KAABA[0]) - sin(lat) * cos(dl)), 360);
  };
  P.distanceToKaaba = function (lat, lng) {
    var a = sin((KAABA[0] - lat) / 2) * sin((KAABA[0] - lat) / 2) +
            cos(lat) * cos(KAABA[0]) * sin((KAABA[1] - lng) / 2) * sin((KAABA[1] - lng) / 2);
    return 2 * 6371 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  };
})();
