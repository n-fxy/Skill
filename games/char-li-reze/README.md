# چار ل ڕێزێ — Çar li rêzê

یاریا چار دانکان ل سەر ئێک ڕێزێ، ب کوردی (بادینی).

- **کۆمپیوتەر** — ئۆفلاین، سێ ئاست: ئاسان، ناڤنجی، زەحمەت
- **دوو کەس** — ئۆفلاین، ل سەر ئێک مۆبایلێ
- **ئۆنلاین** — دگەل هەڤالەکی: ژوورەکێ چێکە و ژمارا وێ بفرێکە بۆ هەڤالێ خۆ

## Install on Android

`CharLiReze.apk` in this folder. Copy it to the phone, open it, and allow
"install unknown apps" when Android asks. Both players install the same APK.

## Layout

- `www/` — the game: one HTML page plus two subset fonts. The same page is the
  Claude artifact and the app's content.
- `android/` — a small WebView app that serves `www/` from its assets.

## Online play

- Inside Claude (artifact): the `room` capability.
- In the app or a normal browser: MQTT over secure WebSocket through two free
  public brokers at once (`broker.emqx.io`, `broker.hivemq.com`). Each player
  publishes a retained presence message (`charlireze/v1/c4-<room>/<player>`)
  holding the whole game (round number and move list); the longest move list
  wins, so a dropped message or a reconnect never loses the game. A last-will
  message clears a player who disconnects.

## Build the APK

Needs JDK 17+ and the Android SDK (platform 34, build-tools 34).

```sh
cd android
export ANDROID_HOME=/path/to/android-sdk
# optional release key; without these the debug key signs the APK
export CHLR_KEYSTORE=/path/to/charlireze.keystore CHLR_KEY_PASS=...
./gradlew assembleRelease
# -> app/build/outputs/apk/release/app-release.apk
```
