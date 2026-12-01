# ئەپێ پاوان (ئەندرۆید)

ئەپەکێ ئیسلامی یێ کوردی (بادینی) یە، و هەمی بێ ئینتەرنێت دئیشیت:

- **قورئان:** ١١٤ سوورەت ب رەسما عوسمانی، و ل ژێر هەر ئایەتەکێ «تەفسیرا ئاسان» یان «وەرگێڕانا بامۆکی» (هەردوو سۆرانی نە).
  لێگەریان د ئایەتان دا، جوزئ، نیشانکرن، جهێ خواندنێ، کۆپیکرن و پارڤەکرن.
- **دەمێن بانگێ:** ل دویڤ باژێڕێ تە یان GPS، دگەل دەمێ مایی بۆ بانگا بێت، رۆژا کۆچی، ٦ رێکێن حسابکرنێ،
  شافعی یان حەنەفی، و گوهۆڕینا هەر دەمەکی ب خولەکان.
- **قیبلە:** قیبلەنامە ب ئامرازێ قیبلەنامێ یێ مۆبایلێ.
- **تەسبیح:** ٨ زکر، و ئارمانجێن ٣٣، ٩٩، ١٠٠ یان بێ سنوور.

## دانانا APK

1. فایلێ APK ل سەر مۆبایلێ ڤەکە.
2. ئەگەر مۆبایلێ پرسیار کر، **Install unknown apps** رێ بدە.
3. ل سەر **Install** بدە.

## کلیلا ئیمزاکرنێ ⚠️

ئەپ ب `pawan-release.jks` هاتییە ئیمزاکرن. ئەڤ فایلە ل ڤێرێ نینە و نابیت ل GitHub بهێتە دانان.
بۆ هەر ڤەرژنەکا نوو هەمان کلیل پێدڤییە.

---

## For developers

- `app/src/main/assets/www/` – the screens (HTML/CSS/JS, Badini UI). They are served to the
  WebView from `https://appassets.androidplatform.net/www/` by `MainActivity.shouldInterceptRequest`,
  so `fetch`, `localStorage` and geolocation work offline. Test them in any browser:
  `cd app/src/main/assets/www && python3 -m http.server` → `http://localhost:8000/index.html`.
- `MainActivity.java` – WebView host: asset server, location permission, `window.PawanNative`
  bridge (`share`, `copy`, `openUrl`, `setSystemColors`), back button → `window.PawanBack()`,
  recovery when the renderer process dies.
- `app/src/main/assets/www/data/` – Quran text and translations, built by
  `tools/build_quran_data.py` (sources and licences listed in the script).
- Prayer times: `www/js/prayer.js` (astronomical calculation; checked against AlAdhan to ±1 minute).

Data sources: Quran text © Tanzil (tanzil.net, verbatim); Tafsiri Asan by Burhan Muhammad-Amin
(via Tanzil/alquran.cloud); Bamoki translation by Muhammad Salih Bamoki (QuranEnc, Rowwad
Translation Center). Fonts: Amiri Quran, Noto Naskh Arabic, Reem Kufi (SIL Open Font License).

```sh
echo "sdk.dir=/path/to/android-sdk" > local.properties
# keystore.properties (not committed): storeFile, storePassword, keyAlias=pawan, keyPassword
gradle assembleRelease bundleRelease
```

Bump `versionCode` in `app/build.gradle` for every release.
