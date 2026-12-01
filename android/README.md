# ئەپێ پاوان (ئەندرۆید)

ئەپەکێ ئەندرۆیدێ یە کو سایتێ پاوان (`https://pawankurdi.pages.dev`) ل ناڤ خۆ ڤەدکەت.
سایت ب خۆ ناهێتە گوهۆڕین: هەر کلیپ یان کتێبەکا ل سەر سایتی زێدە ببیت، ب خۆ د ئەپێ دا ژی دیار دبیت.

- پەڕێن سایتی د ناڤ ئەپێ دا ڤەدبن.
- PDF، یوتیوب، تیکتۆک، واتسئاپ و لینکێن دی د ئەپا خۆ یان د براوزەری دا ڤەدبن.
- دوگمەیا «پاش» کلیپێ دگریت، پاشان دزڤڕیتە پەڕا بەری.
- دەمێ ئینتەرنێت نەبیت، پەیامەکا کوردی و دوگمەیا «دیسان هەولبدە» دیار دبن.
- Android 7 تا Android 16.

## دانانا APK ل سەر مۆبایلێ

1. فایلێ `pawan.apk` ل سەر مۆبایلێ ڤەکە.
2. ئەگەر مۆبایلێ گۆت «Install unknown apps»، رێ بدە (Allow).
3. ل سەر **Install** بدە.

## کلیلا ئیمزاکرنێ (گرنگ ⚠️)

ئەپ ب کلیلا `pawan-release.jks` هاتییە ئیمزاکرن. ئەڤ کلیلە و پاسۆردا وێ ل ڤێرێ نینن، و نابیت ل GitHub بهێنە دانان.
وان ل جهەکێ پاراستی بپارێزە. بۆ ڤەرژنێن نوو یێن ئەپێ ئەو پێدڤینە. ئەگەر بهێنە ونداکرن،
خەلک نەشێن ئەپێ نوو بکەن و دڤێت ئەپێ کەڤن ژێببەن و یێ نوو دابنێن.

---

## Build (for developers)

Plain Java, no AndroidX. Needs JDK 17+, Gradle 8.13+, Android SDK platform 36.

```sh
echo "sdk.dir=/path/to/android-sdk" > local.properties
# keystore.properties (not committed):
#   storeFile=/path/to/pawan-release.jks
#   storePassword=...
#   keyAlias=pawan
#   keyPassword=...
gradle assembleRelease bundleRelease
# APK: app/build/outputs/apk/release/app-release.apk
# AAB (Google Play): app/build/outputs/bundle/release/app-release.aab
```

Bump `versionCode` in `app/build.gradle` for every release.
