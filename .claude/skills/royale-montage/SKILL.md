---
name: royale-montage
description: >-
  Clash Royale–style vertical gaming video editing (Reels/TikTok/Shorts, 9:16) with
  Kurdish (Badini/Sorani), Arabic or English captions. Use whenever the user sends a
  voice-over, narration or gameplay clip for a Clash Royale / mobile-gaming video and
  asks to edit or montage it ("کلاش ڕۆیاڵ", "کلاش رویال", "Clash Royale", "مونتاژ بکە",
  "کلیپەکێ وەک ڤێ چێکە", "giveaway video", "make a gaming video from this voice-over"),
  or asks for "the Clash Royale style" / "the royale skill". Produces a fully animated
  video: game-title lettering (gold + white, thick dark outline, 3D extrude) whose words
  pop in as they are spoken, floating reward icons (chests, coins, crowns, trophies, gems,
  gifts), falling gold coins and reward cards, reward/info cards with headers, word-by-word
  subtitles in dark pills, counting numbers, coin bursts, whip-slide transitions, game-UI
  sound effects and an outro with the user's account name.
---

# Royale Montage (مونتاژا کلاش ڕۆیاڵێ)

A procedural motion-graphics engine (Python + PIL + ffmpeg) that turns a narrated clip
into a fast, colourful, Clash Royale–style gaming video. You write a scene plan (JSON)
from the narration; the engine renders everything. All icons and backgrounds are drawn
by code (original artwork, no game assets). The user's own gameplay footage, screenshots
and posters can be used as backgrounds and panels.

Skill root: the folder containing this file (call it `$SK`). Scripts are in `$SK/scripts`.

## What to collect before editing (ask once, briefly, in the user's language)

1. **The voice-over** (audio or a video with narration). Required.
2. **The narration text** — Whisper has no Kurdish, so for Kurdish always ask for the
   script (or read it from burned-in subtitles). `*word*` marks a keyword (gold).
3. **Account name + @handle** for the outro (and optional logo image). Never use another
   creator's name, handle or logo.
4. Optional: the user's **gameplay clips** (background footage), **images** (screenshots,
   giveaway posters, card/emote images they own), a **music** file (it is ducked under the
   voice). Without footage the engine uses its own animated backgrounds.

Content rule: prizes, numbers, dates and giveaway rules come only from the user's
narration/script. Never invent them, and never present another creator's giveaway as the
user's. Do not ask about style choices: the style below is fixed.

## Workflow

```bash
SK=~/.claude/skills/royale-montage          # or wherever this skill lives
pip install -q opencv-python-headless 2>/dev/null   # only needed for clean_text
W=work_<name>; mkdir -p $W

# 1. Inspect: voice.wav, info.json (speech segments, pauses), contact.jpg
python3 $SK/scripts/prep.py INPUT.mp4 -o $W

# 2. Word timings (pick one)
python3 $SK/scripts/align.py --audio $W/voice.wav --text script.txt -o $W/words.json      # Kurdish: user's script
python3 $SK/scripts/align.py --audio $W/voice.wav --chunks chunks.json -o $W/words.json   # known phrase times
python3 $SK/scripts/align.py --audio $W/voice.wav --srt subs.srt -o $W/words.json
python3 $SK/scripts/transcribe.py $W/voice.wav -o $W/words.json --lang en                 # en/ar only (faster-whisper)

# 3. Write $W/plan.json (see "Plan format"); scene starts = phrase starts in words.json.

# 4. Preview stills and LOOK at them before rendering
python3 $SK/scripts/render.py $W/plan.json --sheet 1.5               # contact sheet (540 px)
python3 $SK/scripts/render.py $W/plan.json --stills 4.2,15.6 --res 1080

# 5. Render (≈ 3 s of compute per second of video on 4 cores; run in background)
python3 $SK/scripts/render.py $W/plan.json -o $W/final.mp4
#    flags: --res 720 (draft) · --no-sfx · --sfx-level -4 · --from/--to
```

Then sample 6–10 frames of the final video (ffmpeg -ss) and check: Kurdish shaped and
in the right order, nothing cut at the edges, captions not hidden by panels, account name
correct. Send the video to the user.

## Plan format (plan.json)

```json
{
  "meta": {"account": "ناڤێ پەیجێ", "handle": "page_name", "logo": null, "lang": "ku",
           "source_video": "gameplay.mp4", "clean_text": null,
           "music": null, "music_db": -17, "tagline": null, "cta": null},
  "audio": "voice.wav",
  "words": "words.json",
  "keywords": ["زێڕ"],
  "subtitles": {"enabled": true, "mode": "word", "size": 62, "y": 0.75},
  "particles": 1.0,
  "scenes": [
    {"type": "hype", "start": 0.0, "bg": "vault", "icon": "badge", "lines": ["15 پاس", "ڕۆیاڵ"]},
    {"type": "hype", "start": 1.6, "icon": "coins", "lines": ["پتر_ژ 4 ملیۆن", "زێڕ"]},
    {"type": "hype", "start": 8.3, "bg": "rays", "icon": "chest:gold", "transition": "zoom",
     "lines": ["مەزنترین", "گیڤئەوەی", "کلاش ڕۆیاڵێ"]},
    {"type": "panel", "start": 13.9, "header": "چاوا بەشدار ببی؟",
     "card": {"title": "4,250,000 زێڕ", "subtitle": "20 سەرکەفتی",
              "items": [{"icon": "chest", "top": "5 سەرکەفتی", "label": "300,000"},
                        {"icon": "chest:purple", "top": "5 سەرکەفتی", "label": "250,000"}],
              "footer": {"title": "چاوا بەشدار ببی؟", "text": "کۆمێنتەکێ بنڤیسە و 2 هەڤالان تاگ بکە"}}},
    {"type": "panel", "start": 17.0, "header": "پۆستێ گیڤئەوەی", "image": "poster.jpg"},
    {"type": "count", "start": 24.4, "value": 1000, "suffix": "+", "icon": "chest:gold", "lines": ["هەمی خەلات"]},
    {"type": "clip", "start": 26.0, "bg": "footage", "header": "ل پرۆفایلێ من"},
    {"type": "outro", "start": 30.5}
  ]
}
```

Scenes are sorted and made contiguous (each ends where the next starts). Times are
absolute seconds on the voice timeline. Paths are relative to plan.json. An outro is
appended automatically after the voice when `meta.account` is set.

| type | use for | fields |
|---|---|---|
| `hype` (`prize`) | prize lists, hooks, announcements, punch lines | `icon`, `lines` (1–3), `header`, `icon_y` (0.29), `icon_size` (0.44 W), `icon_at`, `burst` (coin burst, default on), `y` (caption centre) |
| `panel` (`card`) | "how to enter", rules, tasks, reward tables, screenshots | `header`, and either `image` (user screenshot/poster, framed) or `card` (built info card: `title`, `subtitle`, `items` [`icon`, `top`, `label`, `at`, `pal`], `footer` {`title`, `text`}, `accent` green/gold/blue/red); subtitles on |
| `count` (`number`) | big numbers (gold, trophies, winners) | `value`, `from`, `count` (s), `prefix`, `suffix`, `decimals`, `icon` (default coins), `lines` |
| `clip` (`footage`) | the user's gameplay at full screen | `header`, `lines`; subtitles on unless `lines` given |
| `outro` | closing | from `meta`: `account`, `handle`, `logo`, `tagline`, `cta` (default «فۆلۆو بکە!») |

Common fields: `bg` (`vault` warm gold treasury · `arena` royal blue · `purple` magic ·
`dark` · `rays` turning sunburst · `footage` · or an image path), `video` (per-scene
footage file), `src_start` (time in the footage; default = synced to the timeline),
`speed`, `clean` ([y0, y1] band, fraction of height, where burned-in captions of the
source clip are inpainted away), `blur`, `dim`, `zoom`, `transition` (`slide` default ·
`slide_left` · `zoom` · `pop` · `flash` · `cut`), `tdur` (0.32), `subs`, `particles`
(false to hide coins/cards). With `meta.source_video` set, scenes default to `bg: footage`
(panels blur and dim it).

Icons: `chest` (`:wood` `:purple` `:blue` `:gold`), `coins`, `coin`, `crown`, `trophy`,
`gem` (`:purple` `:green` `:red` `:blue`), `gift` (`:red` `:purple` `:blue` `:green`),
`badge` (gold crown badge), `star`, `card:<icon>` (reward card), or a PNG path (the
user's own transparent image).

## Captions (how the words are timed)

- `lines`: line 1 is gold, line 2 white, line 3 smaller white (`count`: white, gold, white).
  A line can also be `{"text": "...", "pal": "green|red|blue|purple|gold|white", "size": 128,
  "at": [t1, t2]}`.
- Each caption word pops in **when it is spoken**: the engine finds the word in
  `words.json` inside the scene window (in order, tolerant of suffixes and punctuation).
  Words not found pop 0.16 s after the previous one. So write caption words exactly as in
  the script; glue words that should pop together with `_` (`پتر_ژ`).
- Keep captions short: 1–3 words per line, numbers in Latin digits (`4`, `800`, `400+`),
  the noun or punch word on the white line.
- Bottom subtitles (`panel`, `clip`): the current word in a dark pill (`mode: "word"`, as
  in the reference) or 2–3-word chunks with the current word gold (`mode: "chunk"`).
  `*keyword*` words are gold.

## Directing the edit (from the reference style)

- **Hook / prize list:** one `hype` scene per spoken phrase, 1.3–2.5 s each, a fitting
  icon per prize (pass → `badge`, gold → `coins`, chests → `chest:*`, emotes → `gift` or
  `star`, skins/tower → `crown`, winners → `trophy`, gems → `gem`). Alternate `vault`,
  `purple`, `arena` backgrounds (or the user's footage).
- **Big announcement** ("biggest giveaway", "new update"): `hype` with `bg: rays`,
  `chest:gold`, `transition: zoom`.
- **Explanations, rules, tasks, how to enter:** `panel` scenes with a short gold header
  (≤ 3 words) and a built `card` (or the user's screenshot); change panel when the
  narration moves to the next task.
- **Numbers:** `count` (counting up, coin burst at the end).
- **Call to action** ("pinned post", "link in bio"): `hype` with a header, then the outro.
- Transitions: keep `slide` for most cuts; `zoom` once or twice for big moments.
- Language: for Kurdish, write captions in the user's dialect (Badini: «پتر، زێڕ، ئەڤە،
  دێ»; Sorani: «زیاتر، زێڕ، ئەمە، دە»). Ask the user to confirm unusual game terms.

## Style (fixed)

| element | Royale style |
|---|---|
| lettering | Noto Kufi Arabic Black (Kurdish/Arabic) and Lilita One (Latin, digits): vertical gold gradient `#FFF8A0 → #FFDC32 → #FFAC00 → #EC7400` or white→ice-blue, dark purple-black outline (`#1A0E26`), 3D extrude, glossy band, soft drop shadow |
| motion | words pop with a back-ease (scale 0.35→1, small rise) on the spoken beat; icons pop + wobble, then bob; coin bursts; panels pop and float; slide transitions with motion blur |
| backgrounds | warm gold treasury with bokeh and coin heaps, royal-blue arena with crown pattern, magic purple, turning sunburst rays, or the user's footage (vivid grade; blurred + dimmed behind panels) |
| particles | falling, spinning gold coins and floating reward cards in three depth layers (big blurred ones only at the edges) |
| cards | navy panel, gold rim, gold title, white sub-labels, icons in a grid (right-to-left for Kurdish/Arabic), footer box with a green outline |
| subtitles | white Kufi in a dark rounded pill at 75 % height, keywords gold |
| sound | voice + synthesized pops, whooshes, coin clinks, ticks, sparkle; optional user music ducked under speech; −14 LUFS |

## Troubleshooting

- Letters disconnected/reversed → Pillow lacks raqm: `pip install arabic-reshaper python-bidi`.
- A caption word pops at the wrong time → it was not found in words.json; give `"at"` times
  or fix the spelling to match the script.
- `transcribe.py` exit 2 → Kurdish or no recogniser: ask for the script, use align.py.
- Footage has burned-in captions → `"clean_text": [0.47, 0.735]` (band of the old text);
  needs opencv-python-headless; without it the band is blurred.
- A render worker failed → run `--stills` at that time to see the traceback.
- Slow machine → `--res 720` for drafts.

Fonts (Noto Kufi Arabic, Lilita One) are under the SIL Open Font License (see `assets/fonts`).
