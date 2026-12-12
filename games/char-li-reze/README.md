# مالا یاریان — Mala yariyan

بیست یاریێن کوردی (بادینی) بۆ ١ تا ٤ کەسان ل سەر ئێک مۆبایلێ، هەمی ئۆفلاین.
ل دەستپێکێ هەلبژێرە چەند کەسن، پاشی یاریەکێ. ئێک کەس: دگەل کۆمپیوتەری، یان ب تنێ.

Twenty Kurdish (Badini) games for 1–4 people on one phone, all offline. Pick how
many people are playing, then a game. One person plays the computer or alone.

**یاریێن لەز — هەمی پێکڤە** (each player has a big button in their corner of the screen)

| یاری | چ یە | کەس |
|---|---|---|
| پاڵدان | push the others off the rug: tap to dash where your arrow points | ١–٤ |
| کرمێن ڕەنگین | worms that leave a line; hold to turn, don't crash | ١–٤ |
| مریشکێن برسی | chickens peck the grains rolling on a tray; most grains wins | ١–٤ |
| بازبازێن | a rope sweeps round; tap to jump over it | ١–٤ |
| تۆپا مێزێ | table ball: drag your paddle, guard your side (2–4 sides) | ١–٤ |
| کێشانا بەنی | tug of war by tapping fast; teams with 3–4 | ١–٤ |
| پێشبڕکێ | one-button car race: slow down before the bends | ١–٤ |
| شەڕێ بەفرێ | snowball fight: your arm swings by itself, tap to throw | ١–٤ |
| ڕاوەستینە! | stop the hidden clock at exactly 10 seconds | ١–٤ |
| حسابا خێرا | press only when the sum is right | ١–٤ |
| ڕەنگ و ناڤ | press only when the colour word matches its ink | ١–٤ |
| بەر، کاغەز، مەقەس | rock paper scissors, everyone picks at once | ١–٤ |
| زوو بکە! | reaction: first to tap when the sun appears | ١–٤ |

**یاریێن تەختی و زاری — نۆرە ب نۆرە**

| یاری | چ یە | کەس |
|---|---|---|
| چار ل ڕێزێ | four in a row (bigger board for 3–4), online for two | ١–٤ |
| خال و خانە | dots and boxes | ١–٤ |
| جووتان ببینە | memory pairs with Kurdish words | ١–٤ |
| پەیژە و مار | snakes and ladders | ١–٤ |
| زار و بەخت | dice push-your-luck, first to 50 | ١–٤ |
| سێ ب سێ | three in a row | ١–٢ |

**یاریێن کۆمێ و پەیڤان**

| یاری | چ یە | کەس |
|---|---|---|
| کێ نزانیت؟ | everyone sees a secret word except one; talk, then vote who doesn't know | ٣–٨ |
| پەیڤا ڤەشارتی | guess the word letter by letter before the flower loses its petals | ١–٤ |

## Install on Android

`MalaYariyan.apk` in this folder. Copy it to the phone, open it, and allow
"install unknown apps" when Android asks. Both players install the same APK.

## Layout

- `www/` — the games: `index.html` (layout and styles), `js/core.js` (players,
  screens, dice, sound, and the "arena" used by the play-at-once games: a
  full-screen canvas with one button per player), one file per game in `js/`,
  `js/words.js` (Kurdish word lists), `js/net.js` (online rooms) and two subset fonts. The same files are the Claude artifact and the app's content.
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
