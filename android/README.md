# ئەپێ پاوان (ئەندرۆید)

ئەپەکێ ئیسلامی یێ کوردی (بادینی) یە، و هەمی بێ ئینتەرنێت دئیشیت:

- **قورئان:** ١١٤ سوورەت ب رەسما عوسمانی، و ل ژێر هەر ئایەتەکێ «وەرگێڕانا بادینی» یا د. ئیسماعیل سگێری، یان «تەفسیرا ئاسان» و «وەرگێڕانا بامۆکی» (سۆرانی).
  لێگەریان د ئایەتان دا، جوزئ، نیشانکرن، جهێ خواندنێ، کۆپیکرن و پارڤەکرن.
- **گوهداریکرنا قورئانێ:** ٢٦ قارئ، رەعد محەمەد کوردی ل پێشیێ.
  ئایەتا دهێتە خواندن رەنگ دبیت، ژ هەر ئایەتەکێ دەست پێ دکەت، و دەمێ شاشە گرتی بیت ژی دخوینیت.
  ب ئینتەرنێتێ، یان **بێ ئینتەرنێت** پشتی دابەزاندنا سوورەتان (ئێک ب ئێک، جوزئا ٣٠، یان هەمی؛ ل پەڕێ «دابەزاندنا قورئانێ»).
- **دەمێن بانگێ:** ل دویڤ باژێڕێ تە یان GPS، دگەل دەمێ مایی بۆ بانگا بێت، رۆژا کۆچی، ٦ رێکێن حسابکرنێ،
  شافعی یان حەنەفی، و گوهۆڕینا هەر دەمەکی ب خولەکان.
- **قیبلە:** قیبلەنامە ب ئامرازێ قیبلەنامێ یێ مۆبایلێ.
- **تەسبیح:** ٨ زکر، و ئارمانجێن ٣٣، ٩٩، ١٠٠ یان بێ سنوور.
- **بانگ:** رعد کوردی، مەککە، مەدینە (درێژ و کورت)، بانگا مزگەفتێ و صباح فخری، ب گوهداریکرنا پێشوەخت؛ دشێی بانگێن خۆ ژی ژ مۆبایلێ زێدە بکەی. ل دەمێ هەر نڤێژەکێ بانگ ب دەنگ دهێت، تەنانەت دەمێ ئەپ گرتی بیت ژی، دگەل دوگمەیا «راوەستاندن».
  بۆ هەر نڤێژەکێ: بانگ، ب تنێ ئاگەهداری، یان نە. ب شێوەیێ بنەڕەت بانگ ب دەنگ دهێت تەنانەت دەمێ مۆبایل ل سەر
  لەرزین، بێدەنگ یان «نەبێزارکرن» بیت (دشێی ڤێ بگوهۆڕی).
  ل سەر پەرێ بانگێ، پشکنینا مۆبایلێ دیار دبیت (ئاگەهداری، باتری، دەنگێ ئالارمێ) دگەل دوگمەیێن چاککرنێ،
  و دوگمەیا **«تاقیکرنا بانگێ پشتی ١ خولەکێ»** دا بزانی بانگ ل سەر مۆبایلا تە دهێت.
- **زکر و دوعا:** حصن المسلم (١٣٢ بەش)، ب ژماردنێ.
- **ناڤێن خودێ (٩٩)**، **رۆژێن پیرۆز** (رەمەزان، جەژن، عەرەفە...) و **خشتەیا مانگانە یا دەمێن بانگێ**.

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
- `app/src/main/assets/www/data/` – Quran text, built by `tools/build_quran_data.py` (sources listed in the
  script). The one text under the ayahs is Tafsira Sanahi (`t4`, with `g4` for the
  ayahs the book explains together and `i4` for words before the first ayah) is added to the same files by
  `tools/build_sanahi.py /path/to/the-book.pdf` from the printed book's PDF (its old Kurdish fonts have no Unicode,
  so the tool maps each glyph by its shape; see the script). The reader shows a group's explanation after its last
  ayah; when the user hides it («بێ تەفسیر») the ayah menu still opens it as «تەفسیرا ساناهی».
- The reader (`views.js` V.surah) shows the pages of the Madinah mushaf: `www/data/mushaf.json`, 604 pages of 15
  lines in the King Fahd Complex's Hafs text, built by `tools/build_mushaf.py CACHE_DIR` from api.quran.com (it places
  words by the page that lists their ayah: the words' own page number is wrong for a few). Where the print puts a surah's name
  at the foot of the page before (21 surahs), it opens the surah's own page here, so every surah starts with its name. The font is
  `fonts/kfgqpc-hafs.ttf` (KFGQPC HAFS Uthmanic Script v18), shipped as it is: its licence allows using and passing it
  on for free but not changing it, so it is never subset or edited. Each page gets the font size that makes its widest
  line fill the width; the other lines are stretched with tatweels where `Q.stretchAt` allows (at most two in a word),
  then their spaces. Under the page: the Tafsira Sanahi of the ayahs that end on it. Copying, sharing and search still
  use the Tanzil text of `data/q/`.
- Prayer times: `www/js/prayer.js` (astronomical calculation; checked against AlAdhan to ±1 minute). The default
  method `KRD` («وەک مزگەفتێن کوردستانێ») is MWL plus the margins the mosques of Zakho and Duhok add (fajr −3,
  sunrise −3, dhuhr +8, asr +8, maghrib +5, isha −2 minutes; matched to the timetable used in Zakho on 3 Dec 2026);
  `PrayerCalc.java` has the same offsets. The Hijri date is Umm al-Qura moved by the `hijriAdj` setting (default
  −1 day, as in Iraq and Kurdistan).
- Hijri date under the lock-screen clock (off by default; switch under «رۆژا مانگا هیجری» in Settings, Android
  only). Apps cannot write on the lock screen, and Samsung's lock screen takes no widgets of other apps, so
  `HijriLock.java` draws the date into the lock-screen wallpaper (`WallpaperManager.FLAG_LOCK`, `SET_WALLPAPER`):
  by default on the user's own wallpaper ("auto": the lock screen's own, else the home screen's, read once the user allows "All files access",
  `MANAGE_EXTERNAL_STORAGE`, which Android 11 and later want for reading the wallpaper; the settings page opens that
  page and the app turns the date on when the user comes back), on a photo the user picks (the photo picker), or on a
  plain dark one; the picture is kept cut to the screen as `files/hijri_bg.jpg`. With "auto", the lock screen's
  wallpaper id is kept after each write; when it changed (the user put a new one there), the new one (the lock
  screen's own, else the home screen's) is taken in and the date written on it; it is looked for each half hour
  while the phone is awake (a non-waking alarm) and at midnight. A 64-bit outline of each written picture (`fp`)
  keeps the app from taking its own dated picture in again when only the id changed. While the lock screen still
  has this app's picture (or one from before 6.3.8 without an id), the home screen's is read instead. The date (`android.icu` Umm
  al-Qura, the `hijriAdj` offset and the screens' month names) is centred just under the clock (a share of the
  height, 0.26) on one line: Kurdish ("١١ رجب ١٤٤٨ ک", the default) in Ruqaa calligraphy (`res/font/aref_ruqaa_bold.ttf`,
  SIL OFL, licence in `assets/fonts/`; Android 7 falls back to serif) or English ("11 Rajab 1448 AH") in the phone's
  own font, as each user picks in settings (`lang`); white with a soft shadow, or near black when the picture there
  is light. No size, colour or position settings (6.3.9 took them out); the settings page shows the app's own drawing of the picture (`hijriLockPreview()`). It is
  written only when the day or a setting changed: an alarm just after midnight, `BootReceiver`, and the app's
  `onResume`. Turned off, the photo goes back without the date (with the plain one, the lock screen gets the
  home-screen wallpaper again). Settings in prefs `hijri`; bridge `hijriLockState()`, `setHijriLock(json)`,
  `pickHijriPhoto()` (only Android 8.1 to 10, where the wallpaper cannot be read), `hijriLockPreview()`, and the
  page hears `Pawan.onHijriLock(ok)`. 5.8 showed it as a notification instead; 5.9
  takes that notification and its channel away once. 6.3.8 added "auto" (tested on the Android 14 emulator).
- Hijri date widget (6.3.12, `HijriWidget.java`, `res/layout*/hijri_widget.xml`): the same date as real text, Kurdish
  in Ruqaa (a picture of the line, `HijriLock.ruqaaLine()`: widgets ignore an app's fonts) or English as text, for the home screen or, on Samsung, the lock screen through Good Lock's LockStar
  (One UI takes no other apps' widgets on the lock screen itself, and some regions lack its own Hijri option).
  `HijriLock.update()` fills it in and keeps the midnight alarm while a widget is placed, even with the wallpaper
  date off.
- Adhan: `PrayerCalc.java` (same maths as prayer.js, verified identical), `Adhan.java` (settings from the
  screens, next exact alarm, notifications), `AdhanReceiver` (fires at prayer time), `AdhanService`
  (foreground playback with a stop action), `BootReceiver` (re-arms after reboot/update/time change).
  While it plays, `AdhanActivity` shows `www/adhan.html` full screen (the notification's full-screen intent,
  so also over the lock screen and turning the screen on; at once while the app is open): a sky drawn for the
  prayer's time, the mosque, rings going out from the minarets, the adhan's words as they are said (each
  recording's phrase starts in the page; `PawanAdhan.track()`/`position()`), "stop"; when the adhan ends by
  itself, the screen closes after 20 s. With "appear on top" allowed, the service opens it by itself also over
  another app in use. Its renderer dying only closes the screen, never the adhan.
  Needs `USE_FULL_SCREEN_INTENT` (on Android 14+ granted to alarm apps; without it the notification still sounds).
  Alarms use `setAlarmClock` (survives Doze and aggressive battery savers; shows the alarm icon). The
  adhan plays on the alarm stream also on vibrate/silent/DND unless the user turns "loud" off, and also
  without notification permission (an in-app bar offers "stop"). Bridge: `testAdhan()` arms a one-off
  test alarm in 60 s through the same receiver; `adhanStatus()` reports notifications, battery
  optimisation, ringer, DND and alarm volume; `openSystemSettings("battery"|"exact"|…)`.
  Uses `USE_EXACT_ALARM`; for Google Play this needs the alarm-app declaration, or switch to
  `SCHEDULE_EXACT_ALARM` and ask the user for the "Alarms & reminders" permission.
- Recitation: `www/js/recite.js` (reciter list, player state, the bottom bar; `P.rec.play(surah, ayah)`;
  `P.reciterSheet()`: the tafsir and keep switches at the top, then the reciters as cards, Kurdish ones first;
  tapping the bar (or pulling it up like a curtain: the sheet follows the finger and opens past a quarter of its height or on a flick, else slides back) opens the player sheet `P.playerSheet()`: surah, ayah slider (`P.rec.go(ayah)`), big controls,
  the reciter with a change button, the tafsir and keep switches, open the surah, stop)
  and `ReciteService.java` (foreground `mediaPlayback` service: MediaPlayer streaming one file per surah over
  https, audio focus, pauses when headphones are unplugged and when the adhan starts, MediaSession + media
  notification with the app's logo (`www/icons/icon-512.png`) as artwork, goes on to the next surah). In the
  browser `navigator.mediaSession` gets the same title, logo and controls. Bridge: `recPlay(json)`, `recCmd(action, ms)`, `recState()`; the
  page polls the state while visible. In the browser an `<audio>` element does the same. The ayah being read comes
  from `data/rec/<reciter>.json` (start of each ayah in ms, built from the mp3quran.net `ayat_timing` API; `null`
  for a surah whose timings did not match the ayah count) and the size of each surah file; rebuild them with
  `tools/build_reciters.py` (keep its list in step with `P.RECITERS`). mp3quran's starts were checked against each
  recording and moved to the pause just before each ayah's first sound (`tools/aligner/`, `tools/timings/`):
  they were often a little early, and for some surahs off by tens of seconds. For the reciters mp3quran has none
  for (maher's murattal; peshawa, luhaidan, badr, mousa's missing surahs, rayan, suwaid and sobhi) they were found in
  the recordings by forced alignment (`tools/aligner/align.py` and `post.py`). A reciter without all 114 surahs on
  the internet (sobhi: 109) has them in `none` in `P.RECITERS` and size 0 in `data/rec/<id>.json`: the app says so
  instead of playing that surah, the downloads list marks it, and both players go on to the next surah he has. Ayah 1 of every surah that starts with separate
  letters (alif-lam-mim, said by their names), and of recordings without a basmala, was found again from the
  opening of each recording (`tools/aligner/first.py`): there it was often seconds late, and the tafsir cut in
  after "alif".
  Parts of a file that are not of the surah are passed over by both players, with the tafsir on or off: `"x"`
  in `data/rec/<reciter>.json` (`{surah: [[from ms, to ms], ...]}`, from `tools/skips.json`), also where a play or
  a seek starts inside one. Raad Kurdi's an-Najm and Ta-Ha were recorded in prayer: an-Najm starts with al-Fatiha
  and the people's amin; in Ta-Ha, after ayah 64 come the takbir, al-Fatiha of the next rak'ah and the amin.
  Islam Sobhi's al-An'am, Ta-Ha, al-Hajj, al-Haqqa and al-Ikhlas start with a piece of an ayah further on (cut from
  a longer recording); his al-Qamar has all of ad-Dukhan after it in the same file: `[from ms, 0]` is the rest of
  the file, and there the surah ends (the last ayah's tafsir, then the next surah), as at the file's end. What each
  file says before ayah 1, and every ayah far longer than its words, was listened to with Whisper to find these.
- Audio tafsir (setting `recTaf`, on by default; switch on the player bar, in the reciter list and in Settings): the reciter reads an
  ayah, then Mamosta Tahsin Doski's explanation of it plays, then the next ayah, for the whole Quran.
  `www/data/tafsir.json` lists, per surah, the clips in `tafsir/NNN/` (`i` = his isti'adha, `0` = his opening
  words, `b` = his basmala, `N` = after ayah N; `z` = their bytes). Al-Fatiha's are in the app (`www/tafsir/001/`),
  the others only on the website (`docs/app/tafsir/`, about 600 MB), streamed or saved for offline listening.
  They were cut from his recorded lessons, which play Minshawi's murattal one ayah (or a few) at a time and then
  explain: `tools/tafsir/` finds Minshawi's recitation in each lesson and keeps what lies between (see its README).
  `recite.js` turns the list into cues (`cuesOf`): pause points at the start of the next ayah in the reciter's file,
  or `-1` = at its end. Only where the reciter stops himself: `"c"` in `data/rec/<reciter>.json`
  (`tools/aligner/stops.py`, from the pauses of each recording) moves a pause point into his pause after the ayah,
  or (0) says he goes on into the next ayah without one; that ayah's clip then waits for his next stop, where the
  explanations since play one after the other (each cue has `clips` and `ayahs`; a clip whose ayah a seek skipped
  is left out). The same for his basmala: with no pause after the reciter's, his comes first. His isti'adha plays only after a reciter who says one (`"i"` in `data/rec/<reciter>.json`;
  al-Fatiha only); his basmala after the reciter's. `ReciteService` builds the same cues itself from the same
  `data/` files (`recPlay` only says `taf`), pauses its MediaPlayer at each one and plays the clips with a second
  MediaPlayer: saved, in the app, or from the website; `recState()` gives `taf` (the ayah explained, 0 = before
  ayah 1, -1 = none). In the browser a second `<audio>` does it, and `sw.js` keeps the clips once heard. A reciter
  without ayah timings for the surah (`null` in its `data/rec` file: the few surahs whose found starts did not pass
  `post.py`'s check) gets no tafsir. Al-Fatiha's ayah starts were checked against the audio
  of every reciter (`FIXED` and `ISTI` in `tools/build_reciters.py`); Minshawi's at-Tawbah timings come from
  quran.com (mp3quran has none).
- Offline listening: `www/js/downloads.js` (`P.dl`, the `#/downloads` screen). In the app `DownloadService.java`
  (foreground `dataSync` service, one surah after the other, resumes `.part` files with a Range request, one progress
  notification with "stop") saves to `noBackupFilesDir/quran/<reciter>/NNN.mp3`, kept out of cloud backups;
  `ReciteService` plays that file when it is there. Bridge: `dlStart(json)`, `dlCancel()`, `dlState()`,
  `dlSaved(rid)`, `dlDelete(rid, surah)`. In the browser the files go to the Cache Storage `pawan-rec` and the
  player asks for them with `?saved=1`, which `sw.js` answers from that cache (in byte ranges for Safari).
  With the audio tafsir on, downloading a reciter's surahs also queues their tafsir after them (`tafBase` in
  `dlStart`), so both play without internet; without internet a tafsir clip that is not saved cannot come, and the
  page says so once a surah (`tafMiss` in `recState()`).
  The audio tafsir is saved the same way under the id `taf` (the screen's second tab): all clips of a surah, in
  `quran/taf/NNN/` with an `ok` file once complete (the list comes from `data/tafsir.json` in the app); on the web
  in the Cache Storage `pawan-taf` with a `tafsir/NNN/ok` entry, which `sw.js` answers first.
- Saving while listening (setting `recKeep`, on by default; switch under the tafsir's in the reciter list and in
  Settings): the surah being heard is saved too, and its audio tafsir when it plays with that reciter. In the app
  `Keeper.java` (called by `ReciteService` for each surah it starts from the internet) fetches one file after the
  other in the background into the same folders (a file still coming ends in `.keep`); on the web `P.dl.keep`
  puts it into the same caches.

Website and iPhone: `python3 android/tools/build_web.py` publishes the same screens to `docs/app/`
(pawankurdi.pages.dev/app, for iPhone via Safari → Add to Home Screen, and any browser) and the
signed APK to `docs/download/pawan.apk` (linked from the site's «ئەپ» section). Run it after changing
`www/` or `res/raw/` and after a release build. In the browser, `js/web.js` adds an offline service
worker, the recordings as .m4a, the adhan while the app is open (browsers cannot wake a closed page),
the iPhone compass permission and true north via `js/decl.js` (WMM2025 declination grid); inside the
Android app it does nothing.

Data sources: Quran text © Tanzil (tanzil.net, verbatim); Tafsira Sanahi (al-Tafsir al-Muyassar, by a group of scholars supervised by Dr. Abdullah
al-Turki), Kurmanji translation by Mamosta Tahsin Ibrahim Doski, 2nd edition 2008, used with his permission, under his
name and with the words unchanged. Mushaf pages: KFGQPC HAFS Uthmanic Script font and text (King Fahd Glorious Quran Printing Complex, free to use and
distribute, unmodified), page lines from quran.com. Fonts: Amiri Quran, Noto Naskh Arabic, Reem Kufi (SIL Open Font License).
Amiri Quran is changed by `tools/quran_font.py` (some marks moved, see there) and `tools/quran_spacing.py` (room
between letters whose marks touch; it also writes `www/js/kashida.js`, the words drawn with a tatweel);
`tools/quran_marks.py` measures how near the marks are in every ayah. The OFL allows this.
Adhan audio (`res/raw/`, all from Wikimedia Commons, silence-trimmed and loudness-matched):
`adhan.ogg` — "Azan.ogg" by Andrewler, CC BY-SA 4.0, cut before the closing dua;
`adhan_fakhri.ogg` — "Call to prayer by Sabah Fakhry.mp3", public domain;
`adhan_madinah.ogg` / `adhan_madinah_short.ogg` — Madinah adhan supplied by the app owner, with the video's opening sound cut off (the short one
is the opening takbir pair joined in the pause to the closing takbir pair, faded out there).
The CC BY-SA edits are shared under the same licence.
`adhan_raad.ogg` — Raad Kurdi adhan, file supplied by the app owner for use in the app (trimmed and loudness-matched).
`adhan_raad2.ogg` — Raad Mohammad Kurdi's adhan "بانگی پیرۆز", the video from his own channel (RaadMohammadKurdi) on archive.org
(item `000172_201910`); the owner asked for this one. Trimmed and loudness-matched; its phrases checked against the video's captions.
`adhan_shakoor.ogg` — Sheikh Ramadan Shakoor's adhan, file supplied by the app owner; the adhan only, cut before
the salawat and dua that follow it in the recording (trimmed and loudness-matched).
`adhan_makkah_fajr.ogg` / `adhan_makkah.ogg` / `adhan_makkah_short.ogg` — Makkah fajr adhan supplied by the app owner;
used whole for fajr, without the two "as-salatu khayrun min an-nawm" phrases for the other prayers, and its opening
four takbirs as the short version.
`adhan_mulla.ogg` / `adhan_mulla_fajr.ogg` / `adhan_mulla_short.ogg` — Sheikh Ali Ahmed Mulla, Masjid al-Haram
broadcasts on archive.org (items `AlharamAlmakki_20140925_1714`, and `AlharamAlmakki_20140912` for fajr); the short one is
the first one's opening four takbirs. Trimmed and loudness-matched. Adhkar: Hisn al-Muslim by
Sa'eed Al-Qahtani, data from Islamic Pro Azkar API (MIT).
Recitations: streamed from mp3quran.net (not stored in the app), with its ayah timings; Rayan al-Muhaisni's from
archive.org (item `a0_20251030aaaaaaaaas`; not `002_20250107`, where 50 files stop early), as a reciter's `url`
in `P.RECITERS` (`P.recBase`); its files are named "NNN - <surah>.mp3", from `named` (`P.recFile`, sent to the
native player and downloader as `files`).

```sh
echo "sdk.dir=/path/to/android-sdk" > local.properties
# keystore.properties (not committed): storeFile, storePassword, keyAlias=pawan, keyPassword
gradle assembleRelease bundleRelease
```

Bump `versionCode` in `app/build.gradle` for every release.
