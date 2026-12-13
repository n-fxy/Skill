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
