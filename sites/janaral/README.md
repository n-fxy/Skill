# Janaral site

The public website lives in its own repo, n-fxy/janaral, served by Cloudflare Pages at https://janaral.pages.dev/.
`python3 -I build_web.py` writes it to `web/` (gitignored); copy `web/` into that repo. Its `data.js` is the content
Janaral edits, so pull it from n-fxy/janaral before rebuilding and never overwrite it with `--reset-data`.

The first version was a Claude artifact:
https://claude.ai/artifact/EQ2HoPvZfyDUSgivJWjaXR

- `template.html`: the page source (Sorani, RTL). `__CARDS__` and `__STATE__` are filled in by `build.py`.
- `build.py`: `python3 -I build.py urls.json` writes `index.html`.
- `urls.json`: card and emote images already uploaded to the artifact's asset store (`/_blob/<id>`).
- `cards_slim.json`: 120 cards (id, key, name, elixir, rarity) from royaleapi cr-api-data.

Editors open the page and use the edit button to add decks, emotes and posts. The page saves itself, so after edits made on the page,
read the live artifact first and rebuild from it instead of republishing `index.html` from here.

## Live Clash Royale data (account page, automatic decks)

`functions/api/[[path]].js` is a Cloudflare Pages Function served at `/api/*` (`_routes.json` keeps every other path static):
`/api/player/<tag>`, `/api/clan/<tag>`, `/api/clans?name=`, `/api/cards`, `/api/meta` (the current decks of the top Path of Legends players, cached about 6 h).
It calls the official API through the RoyaleAPI proxy (`proxy.royaleapi.dev`) with the key from the Cloudflare secret `CR_API_KEY`;
the key is created at developer.clashroyale.com with the allowed IP `45.79.218.79`. Without the secret every endpoint answers `503 {"error":"no_key"}`
and the page shows a "coming soon" note.

Emotes: 41 of the 51 play the real in-game animation. Seven of them (`*_g.webp`) were cut from recordings of the game's own emote animation, with the blue background keyed out.
The other 10 are still pictures until a recording of their in-game animation is available.

Stickers: `make_stickers.py` makes a 512x512 sticker of every emote into `assets/stickers/` (copied to `web/img/stickers/`):
`<name>.webp` for WhatsApp (transparent; animated ones stay animated within WhatsApp's 500 KB and 10 s, still ones within 100 KB)
and `<name>.png`; for each animated one also `<name>.gif` (512x512 transparent) and `<name>.mp4` (720x720 H.264, the emote on one
flat colour: green, or blue/magenta for a green emote; looped to at least 4 s). The GIF and MP4 keep every frame at the emote's
own speed (at least 15 frames a second, as in the game): a GIF over 3 MB is made smaller (448/384/320 px), not choppier.
The emote dialog has a tab per app with its own files and steps (a website cannot add a sticker to an app itself; a shared file arrives as a photo):
WhatsApp: the PNG through its own "Create sticker" (+). Its + also takes the GIF and keeps it animated, but draws a white
rectangle around it; Sticker.ly (+ → Animated → the GIF → Add to WhatsApp; a pack needs at least 3 stickers) adds it without one.
Instagram: Stories/Reels → sticker → Cutouts with the PNG, or the MP4 for an animated sticker.
TikTok: Stickers → photo icon with the PNG; the MP4 as a CapCut overlay with Chroma key for an animated one.
Sources are the largest copies in the royale-montage pack (`assets/cr_anim`, `assets/cr`); with `--sr RealESRGAN_x4plus.pth`
sources under 240 px are enlarged with Real-ESRGAN instead of plain resizing.
