# Shev Icons — شەڤ

Icon packs for Android in five styles. Each pack has 826 icons that cover 22,000+ app entries.
(«شەڤ» means night.)

| Style | App name | Look | Download |
|---|---|---|---|
| ڕەش · Dark | Shev Dark | white glyphs on glossy black squircles | [`ShevDark-v1.2.apk`](release/ShevDark-v1.2.apk) |
| ڕەنگین · Color | Shev Color | brand-coloured glyphs on black | [`ShevColor-v1.2.apk`](release/ShevColor-v1.2.apk) |
| شیشە · Glass | Shev Glass | white glyphs on frosted, see-through glass | [`ShevGlass-v1.2.apk`](release/ShevGlass-v1.2.apk) |
| شیشەیا ڕەنگین · Glass Color | Shev Glass Color | brand-coloured glyphs on frosted glass | [`ShevGlassColor-v1.2.apk`](release/ShevGlassColor-v1.2.apk) |
| شین · Blue | Shev Blue | white glyphs on a navy-to-blue gradient | [`ShevBlue-v1.2.apk`](release/ShevBlue-v1.2.apk) |

Each style is its own app, so you can install one or several. None of them changes your home screen app.

## Install and apply

1. Open the APK on your phone. Android asks you to allow installs from that app
   ("Install unknown apps") the first time.
2. Open the app (for example **Shev Dark**) and tap **جێبەجێکرن · Apply**.

**Samsung (One UI Home).** Samsung's home screen can't use icon packs directly. You apply them with
Samsung's own **Theme Park** app, and your home screen stays as it is:

1. Install Theme Park from Galaxy Store (or open it from Good Lock).
2. In Theme Park: **Icon** → **Create new** → **Iconpack** → pick **Shev Dark** (or another Shev style).
3. **Save**, then **Apply**.

To undo, go to Settings → Themes → My stuff → Icons → Default. The **Apply** button and the Samsung card in the app
show these steps and open Theme Park, or its Galaxy Store page if it isn't installed.

Theme Park isn't offered in every country, and it hasn't been tested with these packs on a real phone. If the pack
doesn't show in its list, use a launcher such as Lawnchair instead.

**Launchers with icon-pack support.** In Nova Launcher, Lawnchair, Niagara or Smart Launcher, tap **Apply** and pick
the launcher. Other launchers open on their own settings page, where you choose the pack.

Apps that have no icon in the pack are drawn small on the style's plate (`iconback`), by launchers that support it.
Tap **داخوازکرن · Request icons** to share the list of apps that have no icon yet, with ready-made `appfilter.xml`
lines, so they can be added in the next version.

## What's inside

| Screen | |
|---|---|
| Apply | On Samsung it shows the Theme Park steps. Otherwise it detects installed launchers, applies the pack directly to Nova, Lawnchair, Niagara, Smart, Action, ADW and Apex, and opens the settings of other launchers. |
| Icons | Browse and search all icons. It also works as the icon picker for Nova, ADW and OnePlus launchers, so you can change a single icon. |
| Request | Lists your apps that don't have an icon yet and shares the list. |
| Wallpapers | Five dark wallpapers, for the home screen, lock screen or both. |

## Build

```bash
# regenerate icons in all five styles, appfilter.xml and wallpapers (needs python3 + numpy + Pillow, node 18+)
tools/regenerate.sh
# build (needs JDK 17+ and the Android SDK, platform 35)
./gradlew assembleRelease              # all five packs; signed with the debug key unless SHEV_KEYSTORE is set
./gradlew assembleDarkRelease          # one pack: Dark, Color, Glass, GlassColor or Blue
./gradlew testDarkReleaseUnitTest      # opens every screen in Robolectric, screenshots in build/screens
```

To sign with your own key, set `SHEV_KEYSTORE`, `SHEV_KEYSTORE_PASSWORD`, `SHEV_KEY_ALIAS` and `SHEV_KEY_PASSWORD`.

How the icons are made (`tools/`):

- `build_map.py` reads the Arcticons `appfilter.xml` (which apps exist, and their launcher activities). It matches each app to a brand glyph from Simple Icons, using both the app title and the drawable name. Common system apps (phone, camera, gallery and so on) get Material Symbols glyphs, and a few popular apps without a free logo get a typographic monogram.
- `render.js` draws each glyph on a superellipse plate with a soft rim and shadow (resvg, 192 px), once per style. The colour styles use each brand's colour from Simple Icons, made lighter where it would be too dark to see on the plate.
- `generate.py` writes the WebP drawables, `res/xml/appfilter.xml` and `drawable.xml` (also copied to `assets/`), the wallpapers and the launcher icons. The Dark style goes to `app/src/main`. Each other style goes to `app/src/<style>/res`, where its Gradle product flavour overrides the icons of the same name.

To add an app, put its `<item component=… drawable=…/>` mapping in `build_map.py`. Use the `SI`, `MS` or `MONO` table, depending on whether the glyph comes from Simple Icons, Material Symbols or a monogram.

## Credits and license

- Brand glyphs: [Simple Icons](https://simpleicons.org) (CC0-1.0). Brand names and logos are trademarks of their respective owners. They are used here only to identify each app on your own home screen.
- System glyphs: [Material Symbols](https://fonts.google.com/icons) (Apache-2.0).
- App component list: [Arcticons](https://github.com/Arcticons-Team/Arcticons) (GPL-3.0).
- Monogram font: Inter (SIL OFL 1.1).

Shev Icons is licensed under the GPL-3.0 (see `LICENSE`).
