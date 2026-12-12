# مالا یاریان — Mala yariyan

شەش یاریێن کوردی (بادینی) بۆ ١ تا ٤ یاریکەران ل سەر ئێک مۆبایلێ، هەمی ئۆفلاین.
ئێک یاریکەر: دگەل کۆمپیوتەری، یان ب تنێ.

| یاری | چ یە | یاریکەر |
|---|---|---|
| چار ل ڕێزێ | four in a row (bigger board for 3–4), online for two | ١–٤ |
| خال و خانە | dots and boxes | ١–٤ |
| جووتان ببینە | memory pairs with Kurdish words | ١–٤ |
| پەیژە و مار | snakes and ladders | ١–٤ |
| زار و بەخت | dice push-your-luck, first to 50 | ١–٤ |
| زوو بکە! | reaction game, everyone at once on one phone | ١–٤ |

## Install on Android

`MalaYariyan.apk` in this folder. Copy it to the phone, open it, and allow
"install unknown apps" when Android asks. Both players install the same APK.

## Layout

- `www/` — the games: `index.html` (layout and styles), `js/core.js` (players,
  screens, dice, sound), one file per game in `js/`, `js/net.js` (online rooms)
  and two subset fonts. The same files are the Claude artifact and the app's content.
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
