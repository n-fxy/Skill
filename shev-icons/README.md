# Shev Icons — شەڤ

A dark icon pack for Android: white glyphs on glossy black squircles, for
826 icons that cover 22,000+ app entries. («شەڤ» means night.)

**Download:** [`release/ShevIcons-v1.1.apk`](release/ShevIcons-v1.1.apk)

## Install and apply

1. Open the APK on your phone. Android asks you to allow installs from that app
   ("Install unknown apps") the first time.
2. Open **Shev Icons** and choose one of these:
   - **Shev Home** (best for Samsung, Pixel and Xiaomi): tap **شاشا سەرەکی یا ڕەش · Dark home screen**
     and confirm. Shev Home becomes your home screen, and every app icon is dark automatically,
     including apps you install later. You don't need another app.
   - **Another launcher**: in Nova Launcher, Lawnchair, Niagara or Smart Launcher, tap
     **جێبەجێکرن · Apply** and pick the launcher.

Apps that have no icon in the pack get a dark version made automatically. Shev Home uses the app's
monochrome "themed icon" (Android 13+) or its logo, drawn white on a black plate. If neither works,
the original icon is drawn small on the plate. Tap **داخوازکرن · Request icons** to share the list of
apps that have no real icon yet (with ready-made `appfilter.xml` lines) and get icons added in the next version.

### Shev Home

- Clock and date (tap the clock to open your alarms), up to 20 favourite apps, and a dock of 4.
- Swipe up, or tap **All apps**, to open the app drawer, which has search. Swipe down to open notifications.
- Long-press an app to add it to the home screen or the dock, move it to the front, remove it, open its app info,
  or uninstall it. Long-press an empty spot to open wallpapers, Shev Icons, or phone settings.
- Shev Home has no widgets or folders. To go back, choose **One UI Home** in Settings → Apps → Default apps → Home app.

## What's inside

| Screen | |
|---|---|
| Dark home screen | Makes Shev Home the default home app, with one system dialog. |
| Apply | Detects installed launchers. It applies the pack directly to Nova, Lawnchair, Niagara, Smart, Action, ADW and Apex. For other launchers it opens the launcher's own settings. |
| Icons | Browse and search all icons. It also works as the icon picker for Nova, ADW and OnePlus launchers, so you can change a single icon. |
| Request | Lists your apps that don't have an icon yet and shares the list. |
| Wallpapers | Five dark wallpapers, for the home screen, lock screen or both. |

## Build

```bash
# regenerate icons, appfilter.xml and wallpapers (needs python3 + numpy + Pillow, node 18+)
tools/regenerate.sh
# build (needs JDK 17+ and the Android SDK, platform 35)
./gradlew assembleRelease          # signed with the debug key unless SHEV_KEYSTORE is set
./gradlew testReleaseUnitTest      # opens every screen in Robolectric, screenshots in build/screens
```

To sign with your own key, set `SHEV_KEYSTORE`, `SHEV_KEYSTORE_PASSWORD`, `SHEV_KEY_ALIAS` and `SHEV_KEY_PASSWORD`.

How the icons are made (`tools/`):

- `build_map.py` reads the Arcticons `appfilter.xml` (which apps exist, and their launcher activities). It matches each app to a brand glyph from Simple Icons, using both the app title and the drawable name. Common system apps (phone, camera, gallery and so on) get Material Symbols glyphs, and a few popular apps without a free logo get a typographic monogram.
- `render.js` draws each glyph in white on a black superellipse with a soft rim and shadow (resvg, 192 px).
- `generate.py` writes the WebP drawables, `res/xml/appfilter.xml` and `drawable.xml` (also copied to `assets/`), the wallpapers and the launcher icon.

To add an app, put its `<item component=… drawable=…/>` mapping in `build_map.py`. Use the `SI`, `MS` or `MONO` table, depending on whether the glyph comes from Simple Icons, Material Symbols or a monogram.

## Credits and license

- Brand glyphs: [Simple Icons](https://simpleicons.org) (CC0-1.0). Brand names and logos are trademarks of their respective owners. They are used here only to identify each app on your own home screen.
- System glyphs: [Material Symbols](https://fonts.google.com/icons) (Apache-2.0).
- App component list: [Arcticons](https://github.com/Arcticons-Team/Arcticons) (GPL-3.0).
- Monogram font: Inter (SIL OFL 1.1).

Shev Icons is licensed under the GPL-3.0 (see `LICENSE`).
