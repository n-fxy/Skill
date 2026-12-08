# سایتێ پاوان — رێبەر

سایتەکێ کوردی یە بۆ کلیپ و دەرسێن شەرعی یێن سەیدای و کتێبێن ئیسلامی (PDF).
هەمی ناڤەڕۆک د ئێک فایلی دا یە: **`docs/content.js`**. تشتەکێ دی پێدڤی ب دەستکاریێ نینە.

---

## ١. زێدەکرنا کلیپەکێ

**ڤیدیۆیێن کەنالێ مە ل یوتیوبێ (youtube.com/@PawanGrop) ب خۆ ل سەر سایتی دیار دبن** (نە Shorts).
دەمێ تو ڤیدیۆیەکا نوو ل یوتیوبێ دادنێی، دێ ل سەری بەشێ «کلیپ و دەرس» دیار بیت (`functions/yt.js`)، و بەش
ژ ناڤێ وێ دهێتە دیارکرن. لیستا هەمییان د `docs/clips.js` دا یە (`android/tools/build_clips.py` وێ دروست دکەت).

کلیپێن دی (تیکتۆک، ئینستاگرام، MP4) ب دەستێ خۆ زێدە بکە:

1. ل GitHub فایلێ `docs/content.js` ڤەکە و ل سەر ✏️ (Edit) بدە.
2. ل ژێر `window.CLIPS = [` رێزەکا نوو ڤە دانە:

```js
{ title: "ناڤێ کلیپی", category: "تەفسیر", video: "https://youtu.be/XXXXXXXXXXX", date: "2026-12-01", duration: "08:15" },
```

3. ل خوارێ ل سەر **Commit changes** بدە. پشتی ١ تا ٢ خولەکان دێ ل سەر سایتی دیار بیت.

ئەڤ لینکە هەمی دئیشن د `video` دا:

| جۆر | نموونە |
|---|---|
| یوتیوب | `https://youtu.be/abc123XYZ00` یان `https://www.youtube.com/watch?v=...` |
| یوتیوب شۆرتس | `https://www.youtube.com/shorts/...` |
| تیکتۆک | `https://www.tiktok.com/@name/video/1234567890` |
| ئینستاگرام | `https://www.instagram.com/reel/...` |
| کلیپێ MP4 | `videos/dars1.mp4` (پێشی کلیپی بخە د پەڕگەها `docs/videos` دا) |

> ئەگەر کلیپ ژ 25MB مەزنتر بیت، باشترە ل یوتیوبێ دانێی و لینکی ل ڤێرێ دانێی.

## ٢. زێدەکرنا کتێبەکا PDF

1. بچە ناڤ پەڕگەها `docs/books` ← **Add file** ← **Upload files** ← PDF ێ هەلبژێرە ← **Commit changes**.
   - ناڤێ فایلی ب پیتێن ئینگلیزی و بێ ڤالاهی بیت، وەک `tafsir-amma.pdf`.
   - فایل دڤێت ژ 25MB کێمتر بیت. ئەگەر مەزنتر بیت، ل Google Drive دانە و لینکی بکار بینە.
2. ل `docs/content.js` ل ژێر `window.BOOKS = [`:

```js
{ title: "ناڤێ کتێبێ", author: "ناڤێ نڤیسەری", category: "تەفسیر", file: "books/tafsir-amma.pdf", pages: 120 },
```

بەرگێ کتێبێ ب خۆ ب رەنگ و نەخشێ ئیسلامی دروست دبیت. ئەگەر وێنەیەکێ بەرگی هەبیت، بخە د `docs/books` دا و `cover: "books/tafsir-amma.jpg"` زێدە بکە.

## ٣. نموونە

ئەگەر رێزەکێ `example: true` تێدا بیت، نموونەیە و ل سەر سایتی «نموونە» ل سەر دیار دبیت. نموونە هەمی هاتنە ژێبرن.

## ٤. ناڤ، دەربارە و تۆڕێن جڤاکی

ل سەرێ `content.js`، د ناڤ `window.SITE` دا:
- `seyda.name` و `seyda.bio`: ناڤ و دەربارەی سەیدای
- `about`: نڤیسینا بەشا «دەربارە»
- `social`: لینکێن یوتیوب، تێلێگرام، تیکتۆک، ئینستاگرام، فەیسبووک، واتسئاپ

---

## لینکێن سایتی

- سەرەکی: **https://pawankurdi.pages.dev** (Cloudflare Pages، ب بێ پارە و بێ نیشانا Netlify)
- یێن دی: `https://pawankurdi.netlify.app` و `https://n-fxy.github.io/Skill/`

هەر گوهۆڕینەکا ل سەر branch ا `claude/java-website-bug-57klwx` بهێتە کرن، ب خۆ ل سەر هەمی لینکان دیار دبیت.

## بەلاڤکرن ل سەر ئینتەرنێتێ (ب بێ پارە)

1. ل GitHub بچە **Settings ← Pages**.
2. ل **Source**، **Deploy from a branch** هەلبژێرە.
3. Branch: `claude/java-website-bug-57klwx` (یان `main` ئەگەر سایت هاتبیتە تێکەلکرن د `main` دا) و Folder: `/docs` ← **Save**.
4. پشتی ١ تا ٢ خولەکان سایت ل ڤێرێ دێ ڤەبیت: `https://n-fxy.github.io/Skill/`

## گرێدانا دۆمەینەکێ (وەک pawankurd.com)

1. دۆمەینی ژ Namecheap یان Cloudflare بکڕە (ب نێزیکی ١٠ تا ١٥ دۆلار ل سالێ).
2. ل جهێ کڕینێ، د بەشا DNS دا ئەڤ تۆمارە دانە:
   - چار تۆمارێن `A` بۆ `@`: `185.199.108.153` و `185.199.109.153` و `185.199.110.153` و `185.199.111.153`
   - تۆمارەکێ `CNAME` بۆ `www` ← `n-fxy.github.io`
3. ل GitHub ← **Settings ← Pages ← Custom domain**، ناڤێ دۆمەینی بنڤیسە و **Enforce HTTPS** هەلبژێرە.
