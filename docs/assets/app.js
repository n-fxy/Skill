(function () {
  'use strict';

  var SITE = window.SITE || {};
  var CLIPS = (window.CLIPS || []).filter(Boolean);
  var YOUTUBE = window.YOUTUBE || { clips: [] };   // clips.js: the channel's clips (android/tools/build_clips.py)
  var BOOKS = (window.BOOKS || []).filter(Boolean);
  var PAGE = { clips: 9, books: 12 };

  // ---------- یاریدەدەر ----------
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var KD = '٠١٢٣٤٥٦٧٨٩';
  var kn = function (v) { return String(v).replace(/\d/g, function (d) { return KD[d]; }); };
  var esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  var icon = function (id) { return '<svg aria-hidden="true"><use href="#i-' + id + '"/></svg>'; };
  var norm = function (s) {
    return String(s || '').toLowerCase()
      .replace(/[ً-ٰٟـ‌‍]/g, '')
      .replace(/[يى]/g, 'ی').replace(/ك/g, 'ک').replace(/ة/g, 'ە')
      .replace(/ێ/g, 'ی').replace(/ۆ/g, 'و').replace(/ڕ/g, 'ر').replace(/ڵ/g, 'ل')
      .replace(/[أإآ]/g, 'ا');
  };
  var hash = function (s) {
    var h = 5381; s = String(s);
    for (var i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) >>> 0;
    return h.toString(36);
  };
  var MONTHS = ['کانوونا دووێ', 'شوبات', 'ئادار', 'نیسان', 'گولان', 'حزیران', 'تیرمەه', 'تەباخ', 'ئەیلوول', 'چریا ئێکێ', 'چریا دووێ', 'کانوونا ئێکێ'];
  var fmtDate = function (d) {
    var m = /^(\d{4})-(\d{1,2})-(\d{1,2})/.exec(d || '');
    return m ? kn(+m[3]) + ' ' + MONTHS[+m[2] - 1] + ' ' + kn(m[1]) : '';
  };

  // ---------- جۆرێ ڤیدیۆیێ ----------
  function parseVideo(url) {
    var u = String(url || '').trim(), m;
    if ((m = u.match(/(?:youtu\.be\/|youtube\.com\/(?:shorts\/|embed\/|live\/|watch\?(?:.*&)?v=))([\w-]{11})/))) {
      return {
        type: 'youtube', id: m[1], vertical: /\/shorts\//.test(u),
        thumb: 'https://i.ytimg.com/vi/' + m[1] + '/hqdefault.jpg',
        embed: 'https://www.youtube-nocookie.com/embed/' + m[1] + '?autoplay=1&rel=0&playsinline=1',
        href: 'https://www.youtube.com/watch?v=' + m[1], label: 'ل یوتیوب ڤەکە'
      };
    }
    if ((m = u.match(/tiktok\.com\/.*video\/(\d+)/))) {
      return { type: 'tiktok', vertical: true, embed: 'https://www.tiktok.com/embed/v2/' + m[1], href: u, label: 'ل تیکتۆک ڤەکە', art: 'تیکتۆک' };
    }
    if ((m = u.match(/instagram\.com\/(?:reels?|p)\/([\w-]+)/))) {
      return { type: 'instagram', vertical: true, embed: 'https://www.instagram.com/p/' + m[1] + '/embed/', href: u, label: 'ل ئینستاگرام ڤەکە', art: 'ئینستاگرام' };
    }
    if (/\.(mp4|webm|m4v|mov)(?:[?#]|$)/i.test(u)) {
      return { type: 'file', src: u, href: u, label: 'داگرتن', download: true };
    }
    if (u) return { type: 'link', href: u, label: 'کلیپێ ڤەکە' };
    return { type: 'none' };
  }

  // ---------- کلیپێن کەنالێ یوتیوبێ ----------
  // the title as written on YouTube, without the hashtags at its end (one inside the sentence stays, as a word); a
  // title that is only the speaker's name, or one word, gets the topic from its hashtags
  var GENERIC = /^(صحابة_رسول_الله.*|صحابة_الرسول|podcast|اكسبلور|مقاطع_دينية|اسلاميات|القرآن_الكريم|تعليم_الأطفال|ذكر_الله)$/;
  var SPEAKER = /^(م|ملا|مەلا|مامۆستا|ماموستا)\s*[.:]/;
  var words = function (s) { return s.replace(/_/g, ' '); };
  function ytTitle(raw) {
    var s = String(raw || '').replace(/\s+/g, ' ').trim();
    var m = /((?:\s*#[^\s#]*)+)\s*$/.exec(s), tags = m ? m[1].match(/#[^\s#]+/g) || [] : [];
    var t = (m ? s.slice(0, m.index) : s).replace(/#([^\s#]+)/g, function (x, w) { return words(w); })
      .replace(/\s*\|\s*/g, ' | ').replace(/[\s|.]+$/, '').trim();
    var topic = tags.map(function (x) { return x.slice(1); }).filter(function (x) { return !GENERIC.test(x); }).map(words);
    var who = SPEAKER.test(t) && t.split(' ').length <= 3;
    if (topic.length && who) t = topic[0] + ' | ' + t;
    else if (topic.length && t.split(' ').length < 2) t = t + ' ' + topic[0];
    return t || s;
  }
  // its part of the site, from the words of the title (hashtags too, not the speakers' names)
  var W = '(?:^|[^\u0600-\u06ff])';
  var CATS = [
    ['دەهـ مزگینی', /دەه[ـ]? مزگینی/],
    ['پاوان پودکاست', /پاوان[ _-]*پودکاست/],
    ['رەمەزان', /[رڕ]ەمەزان|رمضان|[رڕ]وژی|لیلة القدر/],
    ['فیتنە', /فیتن/],
    ['صەحابە', new RegExp('صەحاب|صحاب|عومەر|' + W + 'عمر|' + W + '[أا]بو ?ب[کك]ر|عثمان|عەلی|' + W + 'علي|زوبەیر|زبير|زبیر|طلحة|عەوف|عبيدة|حوذیف|سەعەد|' + W + 'سعد')],
    ['خێزان', /هەڤژین|زەواج|غیرەت|زاروک|دەیباب/],
    ['عەقیدە', /شبهات|مللەتێ|عقيدة|عەقیدە|توحید/]
  ];
  function ytCat(raw) {
    raw = String(raw || '');
    // (a speaker: "م." and the two words of his name)
    var s = raw.replace(/#[^\s#]*/g, ' ').replace(/(^|\s)(م|ملا|مەلا|مامۆستا|ماموستا)\s*[.:]\s*[^\s|/()]+(\s+[^\s|/()]+)?/g, ' ') +
      ' ' + words((raw.match(/#[^\s#]+/g) || []).join(' '));
    for (var i = 0; i < CATS.length; i++) if (CATS[i][1].test(s)) return CATS[i][0];
    return 'ئامۆژگاری';
  }
  function ytClip(x) {
    return { title: ytTitle(x.t), category: ytCat(x.t), date: x.d || '', duration: x.len || '',
      video: (x.s ? 'https://www.youtube.com/shorts/' : 'https://youtu.be/') + x.id };
  }
  function prep(c) {
    c._v = parseVideo(c.video);
    c._id = c.id || (c._v.id || hash(c.title + '|' + (c.video || '')));
    c._q = norm([c.title, c.category, c.description].join(' '));
    return c;
  }
  CLIPS.forEach(prep);
  // the channel's clips after the ones added by hand in content.js (a clip only once); not its Shorts (the owner
  // does not want them on the site)
  var have = {};
  CLIPS.forEach(function (c) { have[c._id] = c; });
  (YOUTUBE.clips || []).forEach(function (x) {
    if (!have[x.id] && !x.s) { var c = prep(ytClip(x)); have[c._id] = c; CLIPS.push(c); }
  });
  BOOKS.forEach(function (b) {
    b._q = norm([b.title, b.author, b.category, b.description].join(' '));
  });

  // ---------- ناڤ و دەربارە ----------
  function fillSite() {
    if (SITE.name) $$('[data-site="name"]').forEach(function (el) { el.textContent = SITE.name; });
    if (SITE.tagline) $$('[data-site="tagline"]').forEach(function (el) { el.textContent = SITE.tagline; });
    if (SITE.name) document.title = SITE.name + ' — دەرس و کتێبێن شەرعی';
    $('#statClips').textContent = kn(CLIPS.length);
    $('#statBooks').textContent = kn(BOOKS.length);
    $('#aboutText').textContent = SITE.about || '';
    $('#year').textContent = kn(new Date().getFullYear());

    var s = SITE.seyda || {};
    if (s.name) {
      var box = $('#seyda');
      box.innerHTML =
        '<div class="seyda-pic">' + (s.photo ? '<img src="' + esc(s.photo) + '" alt="">' : esc(s.name.replace(/^سەیدا\s*/, '').charAt(0))) + '</div>' +
        '<div><h3>' + esc(s.name) + '</h3>' + (s.bio ? '<p>' + esc(s.bio) + '</p>' : '') + '</div>';
      box.hidden = false;
    }

    var NETS = [
      ['youtube', 'یوتیوب', '#e62117'], ['telegram', 'تێلێگرام', '#2aa3df'], ['tiktok', 'تیکتۆک', '#25f4ee'],
      ['instagram', 'ئینستاگرام', '#e1306c'], ['facebook', 'فەیسبووک', '#1877f2'], ['whatsapp', 'واتسئاپ', '#25d366']
    ];
    var soc = SITE.social || {};
    var html = NETS.filter(function (n) { return soc[n[0]]; }).map(function (n) {
      return '<a href="' + esc(soc[n[0]]) + '" target="_blank" rel="noopener"><i style="--c:' + n[2] + '"></i>' + n[1] + '</a>';
    }).join('');
    $('#social').innerHTML = html;
    $('#socialFooter').innerHTML = html;
  }

  // ---------- لێگەریان و بەش ----------
  var state = { q: '', clipCat: '', bookCat: '', clipN: PAGE.clips, bookN: PAGE.books };

  function chips(list, el, key) {
    var counts = {}, order = [];
    list.forEach(function (x) {
      var c = x.category || '';
      if (!c) return;
      if (!counts[c]) { counts[c] = 0; order.push(c); }
      counts[c]++;
    });
    el.hidden = order.length < 2;
    if (el.hidden) return;
    var make = function (val, label, n) {
      return '<button class="chip" role="tab" type="button" data-val="' + esc(val) + '" aria-selected="' + (state[key] === val) + '">' +
        esc(label) + '</button>';
    };
    el.innerHTML = make('', 'هەمی', list.length) + order.map(function (c) { return make(c, c, counts[c]); }).join('');
    if (el._bound) return;
    el._bound = true;
    el.addEventListener('click', function (e) {
      var b = e.target.closest('.chip'); if (!b) return;
      state[key] = b.getAttribute('data-val');
      $$('.chip', el).forEach(function (x) { x.setAttribute('aria-selected', x === b); });
      if (key === 'clipCat') { state.clipN = PAGE.clips; renderClips(); } else { state.bookN = PAGE.books; renderBooks(); }
    });
  }

  function match(x, cat) {
    if (cat && x.category !== cat) return false;
    if (!state.q) return true;
    return state.q.split(/\s+/).every(function (w) { return x._q.indexOf(w) > -1; });
  }

  // ---------- کلیپ ----------
  function clipThumb(c) {
    var v = c._v, inner;
    if (c.thumb) inner = '<img src="' + esc(c.thumb) + '" alt="" loading="lazy">';
    else if (v.thumb) inner = '<img src="' + esc(v.thumb) + '" alt="" loading="lazy">';
    else if (v.type === 'file') inner = '<video src="' + esc(v.src) + '#t=0.5" preload="metadata" muted playsinline tabindex="-1"></video>';
    else inner = '<div class="thumb-art"><span>' + esc(v.art || c.category || SITE.name || '') + '</span></div>';
    return '<div class="thumb">' + inner +
      '<span class="play">' + icon('play') + '</span>' +
      (c.example ? '<span class="badge">نموونە</span>' : '') +
      (c.duration ? '<span class="dur">' + esc(c.duration) + '</span>' : '') + '</div>';
  }

  function metaLine(cat, extra) {
    var parts = [];
    if (cat) parts.push('<span class="cat">' + esc(cat) + '</span>');
    extra.forEach(function (x) { if (x) parts.push(x); });
    return parts.join('<span class="dot"></span>');
  }

  function renderClips() {
    var list = CLIPS.filter(function (c) { return match(c, state.clipCat); });
    var shown = list.slice(0, state.clipN);
    $('#clipGrid').innerHTML = shown.map(function (c) {
      return '<button class="clip" type="button" data-id="' + esc(c._id) + '">' + clipThumb(c) +
        '<div class="clip-body"><div class="meta">' + metaLine(c.category, [esc(fmtDate(c.date))]) + '</div>' +
        '<h3>' + esc(c.title) + '</h3></div></button>';
    }).join('');
    var empty = $('#clipEmpty');
    empty.hidden = list.length > 0;
    empty.textContent = CLIPS.length ? 'چ کلیپ ب ڤێ لێگەریانێ نەهاتنە دیتن.' : 'هێشتا چ کلیپ نەهاتینە دانان.';
    $('#clipMore').hidden = list.length <= state.clipN;
  }

  // ---------- کتێب ----------
  var COVERS = ['#14306a', '#0f4d3f', '#5c1a2a', '#3d2a14', '#0f4656', '#3a2357'];

  function bookLinks(b) {
    var f = String(b.file || '').trim(), m;
    if (!f) return null;
    if ((m = f.match(/drive\.google\.com\/(?:file\/d\/|open\?id=|uc\?(?:.*&)?id=)([\w-]+)/))) {
      return { read: 'https://drive.google.com/file/d/' + m[1] + '/view', dl: 'https://drive.google.com/uc?export=download&id=' + m[1], ext: true };
    }
    return { read: f, dl: f, ext: /^https?:/i.test(f) };
  }

  function renderBooks() {
    var list = BOOKS.filter(function (b) { return match(b, state.bookCat); });
    var shown = list.slice(0, state.bookN);
    $('#bookGrid').innerHTML = shown.map(function (b) {
      var L = bookLinks(b);
      var cover = b.cover
        ? '<img src="' + esc(b.cover) + '" alt="" loading="lazy">'
        : '<div class="cover-art" style="--c:' + COVERS[parseInt(hash(b.title), 36) % COVERS.length] + '">' + icon('star') +
          '<strong>' + esc(b.title) + '</strong><span class="rule"></span>' + (b.author ? '<em>' + esc(b.author) + '</em>' : '') + '</div>';
      var note = b.example ? 'ئەڤە نموونەیە' : 'فایل هێشتا نەهاتییە دانان';
      var actions = L
        ? '<a class="btn btn-solid btn-sm" href="' + esc(L.read) + '" target="_blank" rel="noopener">' + icon('eye') + 'خواندن</a>' +
          '<a class="btn btn-line btn-sm" href="' + esc(L.dl) + '"' + (L.ext ? ' target="_blank" rel="noopener"' : ' download') + '>' + icon('download') + 'داگرتن</a>'
        : '<span class="btn btn-solid btn-sm" aria-disabled="true" title="' + note + '">' + icon('eye') + 'خواندن</span>' +
          '<span class="btn btn-line btn-sm" aria-disabled="true" title="' + note + '">' + icon('download') + 'داگرتن</span>';
      return '<article class="book"><div class="cover">' + cover +
        (b.example ? '<span class="badge">نموونە</span>' : '') + '</div>' +
        '<div class="book-body"><h3>' + esc(b.title) + '</h3><div class="meta">' +
        metaLine(b.category, [b.author ? esc(b.author) : '', b.pages ? kn(b.pages) + ' لاپەڕ' : '']) +
        '</div><div class="book-actions">' + actions + '</div></div></article>';
    }).join('');
    var empty = $('#bookEmpty');
    empty.hidden = list.length > 0;
    empty.textContent = BOOKS.length ? 'چ کتێب ب ڤێ لێگەریانێ نەهاتنە دیتن.' : 'هێشتا چ کتێب نەهاتینە دانان.';
    $('#bookMore').hidden = list.length <= state.bookN;
  }

  // ---------- پلەیەر ----------
  var dlg = $('#player');

  function openClip(id, push) {
    var c = CLIPS.filter(function (x) { return x._id === id; })[0];
    if (!c) return;
    var v = c._v, media = $('#playerMedia');
    media.className = 'player-media' + (v.vertical || c.vertical ? ' vertical' : '');
    if (v.embed) {
      media.innerHTML = '<iframe src="' + esc(v.embed) + '" title="' + esc(c.title) + '" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>';
    } else if (v.type === 'file') {
      media.innerHTML = '<video src="' + esc(v.src) + '" controls autoplay playsinline' + (c.thumb ? ' poster="' + esc(c.thumb) + '"' : '') + '></video>';
    } else {
      media.innerHTML = '<div class="player-note">' + icon('star') + '<p>' +
        (c.example
          ? 'ئەڤە کلیپەکێ نموونەیە. لینکێ کلیپا خۆ ل فایلێ <code>content.js</code> دانە دا ل ڤێرێ دیار ببیت.'
          : v.type === 'link' ? 'ئەڤ کلیپە ل سەر سایتەکێ دی یە. ل خوارێ ل سەر «کلیپێ ڤەکە» بدە.' : 'لینکێ ڤێ کلیپێ هێشتا نەهاتییە دانان.') +
        '</p></div>';
    }
    $('#playerMeta').innerHTML = metaLine(c.category, [esc(fmtDate(c.date)), c.duration ? '<span dir="ltr">' + esc(c.duration) + '</span>' : '']);
    $('#playerTitle').textContent = c.title || '';
    $('#playerDesc').textContent = c.description || '';
    var acts = '<button class="btn btn-line btn-sm" type="button" data-share>' + icon('share') + 'لینکێ کلیپێ ب پارڤە بکە</button>';
    if (v.href) {
      acts += '<a class="btn btn-solid btn-sm" href="' + esc(v.href) + '"' +
        (v.download ? ' download' : ' target="_blank" rel="noopener"') + '>' + icon(v.download ? 'download' : 'external') + esc(v.label) + '</a>';
    }
    $('#playerActions').innerHTML = acts;
    if (!dlg.open) { if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', ''); }
    if (push !== false) history.replaceState(null, '', '#clip=' + encodeURIComponent(c._id));
  }

  function closeClip() {
    $('#playerMedia').innerHTML = '';
    if (dlg.open) { if (dlg.close) dlg.close(); else dlg.removeAttribute('open'); }
    if (/^#clip=/.test(location.hash)) history.replaceState(null, '', '#clips');
  }

  // ---------- پەیام ----------
  var tt;
  function toast(msg) {
    var t = $('#toast'); t.textContent = msg; t.classList.add('show');
    clearTimeout(tt); tt = setTimeout(function () { t.classList.remove('show'); }, 2200);
  }

  function share(title) {
    var url = location.href;
    if (navigator.share) { navigator.share({ title: title, url: url }).catch(function () {}); return; }
    if (navigator.clipboard) {
      navigator.clipboard.writeText(url).then(function () { toast('لینک هاتە کۆپیکرن ✓'); }, function () { prompt('لینکی کۆپی بکە:', url); });
    } else { prompt('لینکی کۆپی بکە:', url); }
  }

  // ---------- رەنگ (رۆناهی / تاری) ----------
  function isDark() {
    var t = document.documentElement.getAttribute('data-theme');
    return t ? t === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  $('#themeBtn').addEventListener('click', function () {
    var next = isDark() ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try { localStorage.setItem('pawan-theme', next); } catch (e) {}
  });

  // ---------- رووداو ----------
  var qt;
  $('#q').addEventListener('input', function (e) {
    clearTimeout(qt);
    qt = setTimeout(function () {
      state.q = norm(e.target.value.trim());
      state.clipN = PAGE.clips; state.bookN = PAGE.books;
      renderClips(); renderBooks();
    }, 120);
  });
  $('#clipGrid').addEventListener('click', function (e) {
    var b = e.target.closest('.clip'); if (b) openClip(b.getAttribute('data-id'));
  });
  $('#clipMore').addEventListener('click', function () { state.clipN += PAGE.clips; renderClips(); });
  $('#bookMore').addEventListener('click', function () { state.bookN += PAGE.books; renderBooks(); });
  $('#bookGrid').addEventListener('click', function (e) {
    var d = e.target.closest('[aria-disabled="true"]');
    if (d) { e.preventDefault(); toast(d.getAttribute('title')); }
  });
  $('#playerClose').addEventListener('click', closeClip);
  dlg.addEventListener('cancel', function (e) { e.preventDefault(); closeClip(); });
  dlg.addEventListener('click', function (e) { if (e.target === dlg) closeClip(); });
  $('#playerActions').addEventListener('click', function (e) {
    if (e.target.closest('[data-share]')) share($('#playerTitle').textContent);
  });

  function fromHash() {
    var m = /^#clip=(.+)$/.exec(location.hash);
    if (m) openClip(decodeURIComponent(m[1]), false);
  }
  window.addEventListener('hashchange', fromHash);

  // نیشاندانا بەشا چالاک د لیستێ دا
  if ('IntersectionObserver' in window) {
    var links = $$('[data-nav]');
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        links.forEach(function (a) { a.classList.toggle('active', a.getAttribute('data-nav') === en.target.id); });
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    ['home', 'clips', 'books', 'app', 'about'].forEach(function (id) { var el = document.getElementById(id); if (el) io.observe(el); });
  }

  // ئەپ: کارتا مۆبایلا سەردانکەری ل پێشیێ و دیار
  (function () {
    var box = $('#apps'); if (!box) return;
    var ua = navigator.userAgent || '';
    var ios = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    var os = ios ? 'ios' : /Android/i.test(ua) ? 'android' : '';
    if (ios) box.classList.add('ios');
    var card = os && box.querySelector('[data-os="' + os + '"]');
    if (card) card.classList.add('mine');
  })();

  // ---------- دەستپێک ----------
  fillSite();
  chips(CLIPS, $('#clipChips'), 'clipCat');
  chips(BOOKS, $('#bookChips'), 'bookCat');
  renderClips();
  renderBooks();
  fromHash();

  // a video put on YouTube after clips.js was made (not a Short): from the channel's feed (functions/yt.js), at the top
  if (window.fetch && YOUTUBE.clips && YOUTUBE.clips.length) {
    fetch('/yt').then(function (r) { return r.ok ? r.json() : []; }).then(function (list) {
      if (!Array.isArray(list)) return;
      var added = list.filter(function (x) { return x && !x.s && /^[\w-]{11}$/.test(x.id); }).reverse().filter(function (x) {
        var c = have[x.id];
        if (c) { if (!c.date && x.d) c.date = x.d; return false; }
        c = prep(ytClip(x)); have[c._id] = c; CLIPS.unshift(c);
        return true;
      });
      if (!added.length) return;
      $('#statClips').textContent = kn(CLIPS.length);
      chips(CLIPS, $('#clipChips'), 'clipCat');
      renderClips();
    }).catch(function () {});
  }
})();
