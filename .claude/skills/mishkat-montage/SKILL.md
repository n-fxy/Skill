---
name: mishkat-montage
description: >-
  Islamic-style vertical video editing ("Mishkat" style) for narrated short videos
  (Reels/TikTok/Shorts, 9:16). Use whenever the user sends a clip, voice-over or
  narration and asks to edit/montage it ("منتج عليه", "مونتاج", "عدّل المقطع",
  "مونتاژ بکە", "edit this clip", "make a video from this voice-over"), or asks
  for this channel's Islamic montage style. Produces a fully animated video:
  zar-afshan manuscript paper, lapis lazuli and night-sky backgrounds with girih
  star lattices, shamsa medallions, mihrab-arch name cards with a hanging lamp,
  gold Qur'an verses, illuminated quote cards, labelled icon medallions that
  appear when the speaker names each thing, word-by-word subtitles (Noto Sans Arabic Bold) on a gold
  plate (Kurdish Badini transcribed automatically), Islamic-geometry transitions,
  NO music (narration + soft paper/air SFX only), the channel logo in the corner,
  an outro with the account and its Instagram/TikTok/YouTube handles, and an
  Instagram cover image. Arabic and Kurdish (Badini/Sorani) supported.
---

# Mishkat Montage (مونتاج مِشكاة)

A procedural motion-graphics engine (Python + PIL + ffmpeg) that turns a narrated
clip into an animated, Islamic-styled vertical video. You write a scene plan
(JSON) from the narration; the engine renders everything. No external assets,
no AI images, no music.

Skill root: the folder containing this file (call it `$SK`). Scripts are in `$SK/scripts`.

## The channel (default brand)

This skill is made for **گروپێ پاوان**. `$SK/assets/brand/brand.json` holds the account
name, handle and social handles; `$SK/assets/brand/logo.png` is the logo. Use them for every
clip (meta `account`, `handle`, `logo` as an absolute path, and the outro `social` rows)
unless the user says the clip is for another account. Talk to the owner in **Kurdish
Badini**, in short messages.

## What to collect before editing (ask once, briefly, in the user's language)

1. **The clip** (video or audio with narration). Required.
2. **Account name** for the outro: the brand above by default; ask only if the user
   says the clip is for another account. Never use another channel's name or logo.
3. **The narration text** if it cannot be transcribed. Kurdish **Badini** is
   transcribed by `transcribe.py --lang badini` (wav2vec2-BERT model; needs
   `pip install torch transformers` and network access to `huggingface.co` and
   `us.aws.cdn.hf.co`). Sorani has no recogniser here, and in a locked-down
   network none works: then ask for the script; `*word*` marks a keyword. If the
   clip already has burned-in subtitles, you may read them from frames instead
   (see "Reading text from an existing video").

Do not ask about style choices: the style below is fixed. Default output 1080x1920, 30 fps.

## Workflow

```bash
SK=~/.claude/skills/mishkat-montage            # or wherever this skill lives
pip install -q fonttools arabic-reshaper python-bidi 2>/dev/null   # small helpers
W=work_<name>; mkdir -p $W

# 1. Inspect the clip: voice.wav, info.json (speech segments, pauses, is_static), contact.jpg
python3 $SK/scripts/prep.py INPUT.mp4 -o $W
#    -> Read $W/contact.jpg. If the picture is generic b-roll (city, nature, not the
#       speaker), the owner prefers voice + motion graphics: drop it (no `footage`
#       scenes). Use `footage` only when the speaker is on screen and the user wants it.

# 2. Word timings for the subtitles (pick one)
python3 $SK/scripts/transcribe.py $W/voice.wav -o $W/words.json --lang ar   # Arabic etc., if a model can load
python3 $SK/scripts/transcribe.py $W/voice.wav -o $W/words.json --lang badini  # Kurdish Badini (Arabic script)
#    Always review an automatic transcript before rendering: rewrite Arabic quotations
#    (Qur'an, hadith, dhikr), which come out phonetically in Kurdish letters, in Arabic
#    script with tashkeel, keeping their word times; fix obvious misspellings; show the
#    text to the user and let them confirm or remove unclear lines.
python3 $SK/scripts/score.py $W/voice.wav tests.json   # which candidate the audio supports
#    Use score.py for every line you changed and every unclear span (see House rules).
#    Edit words.json directly: re-spread a corrected line over the same start/end,
#    "k": 1 marks a keyword, "br": true starts a new subtitle line.
python3 $SK/scripts/align.py --audio $W/voice.wav --text script.txt -o $W/words.json   # user's script
python3 $SK/scripts/align.py --audio $W/voice.wav --srt subs.srt -o $W/words.json
python3 $SK/scripts/align.py --audio $W/voice.wav --chunks chunks.json -o $W/words.json # known phrase times

# 3. Write $W/plan.json (see "Plan format"); scene times come from words.json.

# 4. Preview stills (fast) and LOOK at them before rendering
python3 $SK/scripts/render.py $W/plan.json --sheet 3          # contact sheet, 1 still / 3 s
python3 $SK/scripts/render.py $W/plan.json --stills 4.2,17.9 --res 1080

# 5. Render (≈ 2.5 s of compute per second of video on 4 cores, run it in background)
python3 $SK/scripts/render.py $W/plan.json -o $W/final.mp4
#    flags: --res 720 (draft) · --no-sfx · --sfx-level -4 · --denoise · --from/--to

# 5b. Speaker on screen: clean portrait for the opening name card
python3 $SK/scripts/portrait.py INPUT.mp4 -o $W/portrait.jpg   # then check portrait_cands.jpg

# 6. Instagram cover (send it with the video)
python3 $SK/scripts/cover.py $W/cover.json -o $W/cover.jpg   # also writes cover_grid.jpg
```

Then sample 6–10 frames of the final video (ffmpeg -ss) and check: text inside
the frame, nothing overlapping the subtitles (y ≈ 0.70–0.82 H), Kurdish/Arabic
shaped correctly, account name correct. Send the video to the user.

## House rules (from the channel owner; they override the defaults below)

0. **Default look: "Archive" (کاغەزا کەڤن), for every video.** Set `meta.style` to
   `"archive"` and leave `bg` unset (or `"archive"`) on all scenes except the outro
   (lapis). This gives an aged **lapis-blue** paper board (gold flecks, gold girih
   watermark, dark navy edges; the owner rejected the reference's brown board as
   "theirs"); `icon`/`pair` become vintage cut-out cards that drop in and get pinned,
   with a hanging red cartouche tag for the label; `strike_at` becomes a red-ink brush X;
   `circle_at` draws a red-ink circle around a card; `seal`/`seal_at` stamps a red wax
   seal; `name` becomes a manuscript leaf (name in ink, epithet in red ink) with the
   portrait as a pinned photo; `quote`/`hadith` become a letter with a headpiece and a wax
   seal after the reveal. Subtitles go plain (cream Noto Sans Arabic Bold, dark shadow, gold keywords) on
   the board's darkened bottom. Optional `heading` (big gold title at the top, e.g. the
   speaker's key phrase) on `icon`/`pair`; on `icon` it can wait for his word (`heading_at`) and
   change mid-scene (`heading2`, `heading2_at`), and the tag can wait (`label_at`) and swap
   (`label2`, `label2_at`). An `icon: "scale"` moves when asked to (owner: "make it move"):
   `balance_at` = it rocks and settles level on that word («وەکێکە»), `tip_at` + `tip` (degrees,
   + = right pan down) = it drops to one side on that word («فەرقییەک»). **Transitions** (owner: "a nice effect between
   sections, from the old times, like the era of our Prophet ﷺ", then "too many, and the
   door/tent/lamp are heavy", then "keep dust and fronds only sometimes, the rest like
   before", then "varied; the yellow one came too often"): on every cut (leave `transition`
   unset) the archive style draws from a varied main set, `tear` (torn paper edge), `ink`
   (spreading ink), `scroll` (parchment unrolls), `star` (turning khatam iris), `arch`
   (mihrab iris), and now and then (about one cut in four) an accent: `sand` (desert-sand
   gust), `palm` (date-palm fronds) or the softened `sweep` (pale gold light). Only when the
   owner asks: `doors` (old Madinah double door), `tent` (Bedouin tent), `lamp` (oil lamp). The order is
   shuffled per clip (seeded by the clip, so every render worker agrees) and reshuffled for
   each new round, never the same cut twice in a row: no two clips share the same order
   (owner's rule). `meta.transitions` sets the main pool, `meta.accent_transitions` the
   occasional ones; `meta.seed` gives a new order. Also available: `tear`,
   `sweep` (gold light), `ink`. The board frame and the logo never move. Inspired by an editorial-collage reference the owner liked, but never copy
   it: no statues, no people, no rubber stamps, no polaroids; use Islamic marks (wax
   seals, cartouches, red-ink manuscript strokes, girih). The older lapis/gold medallion
   look is still available (omit `style`, or `"classic": true` on one scene).

1. **Everything on screen follows the speech.** For each concrete thing the speaker
   names (the dhikr, morning/evening, the heart, protection, calamity, a drone, a
   cannon…) show an `icon` medallion, or a `pair` for two things said together, with
   **his own word** as the label, appearing at that word's time from words.json
   (`start`, `item_at`). When he negates it ("…تووشی وی نابن") cross it out with
   `strike_at` at the negating word. Ornamental scenes (`lamp`, `lamps`, `khatam`,
   `crescent`, `arcade`, `mandala`, `girih`, `medallion`) only bridge passages with no
   concrete noun. If no icon fits, draw a new one in `house.py` (`ICONS`).
2. **Subtitles on every clip, for every spoken word.** All scenes `"subs": true`,
   except a hadith/verse card that already reveals the same words. Never leave speech
   without subtitles and never invent words.
3. **Keep what the speaker actually says.** Dialect forms stay (e.g. بێژتن, ناکن, بت),
   Arabic quotations exactly as he says them (e.g. «لَمْ يُصِبْهُ», not a textbook
   variant). Single Arabic words used inside a Kurdish sentence are spelled in Kurdish
   letters exactly as the owner spells them (فكأنما → «فەکەئە نەما»); when he
   corrects a word, copy his spelling letter for letter. Only whole quotations go in
   Arabic script. For every changed or unclear span, run `score.py`. If it's still unclear,
   ask the owner for that one word. Use the word the owner gives, and remove a line
   when he says remove.
4. **Subtitle look** (classic look; the archive look uses plain subtitles, rule 0):
   Noto Sans Arabic Bold on the gold-framed plate, size 70, `y` 0.77,
   `max_words` 6, lines broken at phrase boundaries; keywords gold (dark) / red ink
   (paper) with an underline.
5. **Colours:** the original palette (lapis, ivory paper, night). The owner rejected
   black-and-gold.
6. **Variety:** never repeat a scene back to back; alternate backgrounds; vary icons and
   ornaments.
7. **Branding:** the logo watermark sits at the top right of every scene (automatic
   when `meta.logo` is set). The outro is the logo medallion, the account name and the
   `social` rows (Instagram, TikTok, YouTube from brand.json). Give the outro 6 s
   (`"end": start + 6`).
8. **Cover:** deliver an Instagram cover with every video (`cover.py`). Title = the
   topic in Badini, the main icon (plus up to two side icons), the key phrase, and an
   optional Arabic line.
   **Caption too, every time** (owner: "the caption you wrote, make it every time"). With
   the video and cover, send a ready-to-paste post caption in Badini, in a code block, and
   save it as `caption.txt` in the work folder:
   - Line 1 is a curiosity question about the topic, ending with 🤍 (e.g. «کێ بوو ئەو
     زەلامێ ئیسلام ب وی ئاشکرا بووی؟ 🤍»).
   - The key quote, exactly as the speaker says it (Arabic in «»), with who said it.
   - «🎙 ماموستا …» with the speaker's name from the name card.
   - A question that invites comments, ending «👇».
   - «سەیڤ بکە و بۆ هەڤالێن خۆ فرێکە.»
   - 4–5 relevant hashtags: #ئیسلام, one or two for the topic, #بادینی, #دهۆک.

   Never add a hadith, verse or claim the speaker didn't say.
9. **No push-in zoom.** The page frame, background and logo stay fixed for the whole
   scene; only icons, text and ornaments move (house.py sets `zoom` to 0 unless a
   scene asks for it).
10. **Cut stray words.** If the clip starts or ends mid-sentence (a leftover fragment
   from the previous sentence), cut it from the audio and shift all times.
11. **No empty scenes.** Every scene shows something the speaker is talking about. Prefer
   an `icon` medallion with his word as the label (e.g. a helmet for «کوڕێ تەلحەی», armour
   for «هۆسا دژوار»); draw a new icon in `house.py` when none fits. Only if no picture is
   possible, give the ornamental scene a gold caption from his words (`text`,
   `text_role: "label_bold"`, `text_at` = the word's time). The owner asked for a picture
   even for an abstract phrase («منقەبەکا گەلەک مەزن» → a medal), so use ornamental scenes
   rarely. A heading alone is empty too: when he talks for seconds before the named things
   appear, show an icon for what he says meanwhile (e.g. the scale tipping on «فەرقییەک»,
   a mosque and the Qur'an for «بسرمان دبن / مەنهەجێ سەلەفی»).
   **Icons the owner chose** (use them for these ideas): worship / عیبادەت → a person
   praying (`worshipper` in sujood, `worshippers` in a row), never a prayer rug alone;
   honour / عیززەت → `flag` (not a shield); strength / قووەت / هێز → `arm` (not armour);
   hiding and fear / ڤەشارتن و ترس → `door_closed`; openness / ئاشکرایی → `door_open`
   (not cloud and sun); a great virtue / منقەبە → `medal`; the Persian state / فارس → `kisra`
   (the great arch of Kisra's palace) and the Roman state / ڕۆم → `rome` (temple with columns),
   never crowns (owner: "doesn't fit, give something nicer with more meaning").
12. **Soft ending.** Never let the clip stop on the last word: fade the voice over the
   last ~0.2 s (`afade=t=out`), pad ~0.8 s of silence (`apad`), start the outro
   ~0.5 s after the last word with `"transition": "light", "tdur": 1.2`.
13. **Speaker on screen → open with his name card.** Take his name (and the topic) from the
   caption burned into the clip (zoom on the lower third to read it exactly). Use a
   `name` card with `"image"`: a clean portrait from `scripts/portrait.py` (crop inside
   the picture so no black bar shows, sharpest frame where he faces the camera, light
   sharpening). Put «ماموستا» in the name line, not as `epithet` (the portrait covers it).
   Keep the card on screen until his first concrete word.
14. **Fillers** («هە»، «ئە») and breaths need no subtitle; every real word does.
15. **Working with the owner:** keep messages short and few questions. Send a contact
   sheet, then the video. When you need something (text, one word), ask for exactly
   that.
16. **Hook the first second (from the channel's Instagram insights).** A 75 s Reel had an
   81 % skip rate and 4 s average watch time. Its first frame was a dark fade and the
   opening was a name card. But the people who stayed shared it more than usual, so the
   content works and the opening loses the viewers. For every video:
   - **Cold open.** Copy the speaker's most striking 2–4 s line (a quote, a punch line)
     to the very start, then a 0.35 s gap, then the clip from its beginning. Shift every
     time in words.json and plan.json by that length.
   - **Show the line from frame 0.** Use a `quote` with `"hook"`: a big gold question or
     title, e.g. «ئەڤ زەلامە کێ بوو؟», and the letter already on screen from the first frame.
   - **Name card after the hook.** It comes once the hook line is finished.
   - **No dark first frame.** The engine no longer fades in. `meta.fade_in` brings the fade
     back, but don't use it for Reels.
   - **Short versions.** Offer 30–45 s cuts, or a long lesson in parts (بەشێ ١، بەشێ ٢).
     Short Reels keep more viewers to the end.

## Plan format (plan.json)

```json
{
  "meta": {"account": "اسم الحساب", "handle": "name", "logo": null,
           "tagline": "تابعونا لمزيد من الفائدة", "lang": "ar", "width": 1080, "fps": 30,
           "source_video": "../INPUT.mp4"},
  "audio": "voice.wav",
  "words": "words.json",
  "keywords": ["الأرض", "الإجماع"],
  "subtitles": {"enabled": true, "size": 58, "max_words": 7},
  "scenes": [
    {"type": "title", "start": 0, "title": "…", "subtitle": "…", "subs": false},
    {"type": "verse", "start": 7.4, "text": "وَإِلَى الْأَرْضِ كَيْفَ سُطِحَتْ",
     "ref": "سورة الغاشية · الآية ٢٠", "reveal": [8.0, 10.2]},
    {"type": "name", "start": 12.1, "name": "ابن تيمية", "epithet": "شيخ الإسلام",
     "dates": "ت ٧٢٨هـ", "note": "مجموع الفتاوى"},
    {"type": "quote", "start": 15, "speaker": "ابن تيمية", "text": "…",
     "source": "مجموع الفتاوى ٢٥/١٩٥", "reveal": [15.4, 19.5]},
    {"type": "number", "start": 20, "value": "٩٤٧", "unit": "ميلادي", "caption": "…"},
    {"type": "points", "start": 24, "heading": "…", "items": [
        {"text": "…", "at": 24.6, "mark": "check"}, {"text": "…", "at": 25.5, "strike_at": 27}]},
    {"type": "text", "start": 29, "bg": "paper", "text": "…", "caption": "…",
     "overlays": [{"type": "seal", "text": "صحيح", "at": 30.2, "x": 0.72, "y": 0.45}]},
    {"type": "footage", "start": 33, "frame": "arch", "caption": "…"},
    {"type": "image", "start": 40, "path": "photo.jpg", "caption": "…"},
    {"type": "icon", "start": 6.6, "bg": "paper", "icon": "shield", "label": "پاراستن"},
    {"type": "icon", "start": 10.6, "icon": "bolt", "label": "بەلا و کارەسات", "strike_at": 17.19},
    {"type": "pair", "start": 18.3, "items": [{"icon": "drone", "label": "درون"},
        {"icon": "cannon", "label": "تۆپ"}], "item_at": [19.15, 20.59]},
    {"type": "hadith", "start": 31.3, "speaker": "حديث شريف", "text": "…", "lines": ["…", "…"],
     "source": "رواه أبو داود والترمذي", "reveal": [33.2, 39.8], "subs": false},
    {"type": "outro", "start": 52.3, "end": 58.3, "social": [
        {"kind": "instagram", "handle": "@groupepawan"}, {"kind": "tiktok", "handle": "@pawan_group"},
        {"kind": "youtube", "handle": "@pawangrop"}]}
  ]
}
```

House-style subtitles: `"subtitles": {"enabled": true, "size": 70, "max_words": 6,
"max_chars": 34, "y": 0.77, "line_h": 1.45}`.

Rules the engine applies: scenes are sorted and made contiguous (each ends where
the next starts; last ends at audio end, or an outro is appended automatically
when `meta.account` is set). Times are absolute seconds on the narration
timeline. Paths are relative to plan.json.

Scene types (all fields optional except those in the example):

| type | use for | notes |
|---|---|---|
| `title` | opening hook | shamsa medallion + gold title + cartouche subtitle. Set `"subs": false` if the title repeats the first sentence |
| `basmala` | optional opener | `text` overrides the basmala |
| `verse` | Qur'an | gold Qur'an text over a turning khatam star; `"font": "hafs"` = Madani mushaf (KFGQPC Hafs font + quran.com `text_qpc_hafs`; use it for every recitation) between the channel's own drawn ayah brackets (gold crescent + khatam medallion, `"brackets": false` to drop them), otherwise Amiri Quran in ﴿﴾; `ayah_num` adds the ayah marker; `reveal` = recitation window; `words` = one start time per word → each word is written in as it is recited and the word being recited glows; `cy`, `size`, `line_h` |
| `recite` / `tilawa` | Qur'an recitation with the reciter on screen | the owner's choice: `"frame": "arch"` (the house mihrab window, `w`/`h`/`cy`) with a name banner (lafita) over its bottom edge: `banner` = the reciter's name (e.g. "القارئ رعد محمد الكردي"), `banner_note` = a second line (sura / ayat), like the lower third of a broadcast but in our design; the verse below written word by word (`words`, `ayah_num`, `font`, `ref`). Other frames exist but the owner rejected them: `"fade"` (verse on top, footage melting in below), `"lawha"` (gold plaque) |
| `quote` / `hadith` | sayings, fatwas, hadith | manuscript leaf + illuminated headpiece (`speaker`), ink-wipe reveal, `source` in red ink; `hook` (+`hook_size`) = cold-open title, card on screen from frame 0 (rule 16) |
| `name` / `person` | scholars, people, places | mihrab arch with hanging lamp; `epithet`, `dates`, `note`, `image` (portrait in a gold ring) |
| `number` | years, counts | counts up (`count_from`, `count:false`), `unit` in a cartouche, `caption` |
| `points` | lists, comparisons, sources | up to 5 cartouches; per item `at`, `mark:"check"`, `strike_at` |
| `text` / `heading` | key phrase | big calligraphy (Ruqaa for Arabic, Amiri for Kurdish), `caption`, `size` |
| `footage` | the user's own video | `frame:"arch"` (window on paper/lapis) or `"full"`; synced to the timeline (`src_start`, `speed`) |
| `image` | a still the user gave | arch window, Ken Burns, warm grade |
| `outro` | closing | account name, `@handle`, optional `logo`, `tagline`; `social` rows (instagram / tiktok / youtube + handle) replace the plain handle; `end` to lengthen; fades to lapis |
| `icon` | a thing the speaker names | gold-rimmed medallion with `icon` + Kufi `label`; `strike_at` draws a red slash; `label_size` |
| `pair` | two things said together | two medallions (first on the right); `items` [{icon, label, strike_at}], `item_at` absolute times; optional `heading` |
| `lamp` / `lamps` / `khatam` / `crescent` / `arcade` / `mandala` / `girih` / `medallion` | bridges without a concrete noun | ornamental; optional gold `text` caption (`text_role`, `size`, `text_y`, `text_at`); `crescent` takes `mosque_y` (0.64 with subtitles); `medallion` takes `logo` |

Icons (`house.ICONS`): fist (a punch), dua (hands raised in supplication), flame (fire; the work of
Satan), handshake (backing / helping someone), shout (a man calling out, hand at his mouth: هاوار),
whisper (people talking about a deed: بەحسێ کوشتنێ), blessing_hands (receiving good from above: قەنجی),
gift, rain_sprout, fruits, help_hand, cry (speech bubble), tasbih, heart, quran, sun, moon, shield, bolt, storm, lantern,
mountain, drone, cannon, flag (battle standard), swords, helmet (warrior), armor (breastplate),
scale (balance: equal/alike, can move), prayer_rug, crown (an empire/state), worshipper (sujood:
worship), worshippers (a row praying: people worshipping), medal (a great virtue), mosque (Islam,
becoming Muslim), door_closed (hiding, fear), door_open (openness), arm (strength), kisra (Persian
state: Taq Kasra arch), rome (Roman state: temple front). In a `pair`, each item may
have its own `strike_at`. `hadith`/`quote` and `verse` accept `lines` (explicit line
breaks; `text` must equal the lines joined by spaces). `"watermark": false` hides the
logo on one scene.

Plan-level options: `"auto_outro": false` (no outro even if `meta.account` is set),
`"end_fade": 1.0` (fade to lapis over the last second), `"subtitles": {"enabled": false}`.

Common fields: `bg` (`paper` · `lapis` · `night`), `transition` (`arch` · `star`
· `page` · `light` · `dissolve` · `dark`, default per type), `tdur` (0.6),
`zoom` (slow push-in, 0.035), `subs` (show subtitles), `overlays` (`seal`: red
stamp with `text`; `label`: cartouche with `text`; both take `at`, `x`, `y` as
fractions of the frame).

## Directing the edit (how to choose scenes)

- One scene per idea, 2–6 s each; change scene when the narration changes
  subject, names a person, cites a source, recites a verse, or says a number.
- Narrator names a scholar → `name`; reads his words → `quote` with `reveal`
  over the reading; recites Qur'an → `verse` with `reveal` over the recitation
  (subtitles are empty there anyway).
- Lists, "old vs new opinion", sources → `points` (`strike_at` for the rejected one).
- Rhetorical punch line → `text` (+ a `seal` for verdicts: صحيح / إجماع / خطأ / ؟).
- Alternate backgrounds so consecutive scenes differ: names on `paper`, quotes
  and numbers on `lapis`, verses and reflective lines on `night`.
- Pick keywords (gold on dark, red ink on paper, with a short underline): 1–2 per
  subtitle chunk, the content words (names, the claim, the number).
- Never invent Qur'an text, hadith wording, citations or dates. Use only what the
  narration or the user provides; if a source is uncertain, omit the volume/page.
- Keep Qur'an text exactly as given, with full tashkeel when available.

## Qur'an recitation clips (tilawa)

When the clip is a recitation (no narration), the verse text *is* the subtitle:

1. Transcribe in Arabic only to find *which* ayat are recited and their word
   times (`transcribe.py --lang ar`, model `medium`; if faster-whisper's audio
   decoder fails, decode with ffmpeg to 16 kHz float32 and pass the array).
2. Take the exact text from the Madani mushaf (King Fahd Complex), never from
   the transcript or memory:
   `curl -s "https://api.quran.com/api/v4/quran/verses/qpc_hafs?chapter_number=<n>"`
   (`text_qpc_hafs`; each ayah ends with NBSP + its Arabic-Indic number: split it
   off and pass it as `ayah_num`). Cut each scene's phrase out of that text by
   word counts (waqf signs are part of their word); assert that the phrases
   joined equal the recited span. Set `"font": "hafs"` on every verse/recite
   scene: the KFGQPC font (`assets/fonts/UthmanicHafs1Ver18.ttf`, unmodified,
   licence beside it) draws open tanween, the mushaf sukun, waqf signs and the
   ayah markers exactly as printed. Do not use Tanzil / alquran.cloud
   `quran-uthmani` with Amiri Quran: its open tanween (U+06ED) shows as a stray
   small meem that is not in the mushaf. Check every phrase on a full-size still.
3. One scene per breath / waqf phrase (3–11 s); `ayah_num` on the phrase that
   ends an ayah; `ref` = "سورة … · الآية …". Alternate `recite` (reciter in the
   arch with the name banner) with `verse` scenes (`cy` ≈ 0.40) on night / lapis /
   paper / archive. The owner wants ornaments ("logos") around every ayah like
   ornate ﴿﴾, but never copied from another channel: use the drawn brackets.
   The owner also wants icon cards ("logos for the Qur'an") on the `verse` scenes, the
   same pinned paper cards with a red tag as the `icon`/`pair` scenes: `"cards":
   [{"icon", "label", "at", "strike_at"}]` (one or two, `at` = the word's time), verse
   moved up to `cy` 0.27. The label is the meaning in Badini, short (مستەک, دوعا,
   لێبۆرین, دلۆڤانی, نیعمەت, هاوار, دوهی), never Qur'an words. The owner rejected
   the sun and a gift for «أَنۡعَمۡتَ» and a speech bubble for هاوار ("not هاوار").
   Take the label from the simple Badini tafsir (تەفسیرا سانەهی, the owner's Qur'an
   app): «أَنۡعَمۡتَ» = «قەنجی» (`blessing_hands`), «يَسۡتَصۡرِخُهُۥ» = «هاوار» (`shout`),
   «بِٱلۡأَمۡسِ» → the people talking about him and the killing, «بەحسێ کوشتنێ»
   (`whisper`: two men, a bubble with the fist; the owner approved it). An icon must
   show what the tafsir says, not a loose association; `strike_at` puts a red
   X on a thing the ayah rejects («فَلَنۡ أَكُونَ ظَهِيرٗا لِّلۡمُجۡرِمِينَ» → handshake
   "پشتەڤانیا تاوانباران"). Never draw a prophet or any person: objects and hands only.
   Keep the reciter (`recite`) scenes without cards.
4. Word times: Whisper starts, moved to the next speech onset when they fall in
   a pause; drop words Whisper invents (e.g. a split tanween). Scene start about
   0.4 s before its first word.
5. Footage: pre-crop with ffmpeg to a clean region (no channel logos, lower
   thirds, black bars, phone notifications) at the footage's aspect (check
   frames from every used moment), avoid upscaling (crop at least its size), `hqdn3d=1.2:1.2:4:4`, lanczos
   scale to the window, `cas=strength=0.6`, crf 12, and pass it as `src`.
   For a sharp delivery set meta `crf` 16, `maxrate` "16M", `preset` "medium". A segment spoiled by a notification gets a
   `verse` scene instead of footage.
6. Optional title (`title` with the sura name and reciter) over a short silence
   prepended to the audio; shift all times by that offset.
7. Render with `--no-sfx`: nothing but the recitation over the Qur'an.
8. Keep the reciter small: the owner found him "too big" at 700×752 in the arch
   and on a 560-wide cover. Use about 600×620 in the video (`w`/`h`, `cy`
   0.236) from a crop that downscales. On the cover use `"portrait"` at
   `portrait_w` ≈ 500 from a wider crop, so the reciter is small inside the arch
   (owner: make him smaller in the frame, not the frame smaller); the banner covers the
   bottom ~15% of the photo, so the crop may reach into a logo strip there (check on
   the render that no logo shows), with `"banner"`/`"banner_note"` and `"verse"` set to the
   complete ayah from `text_qpc_hafs`, never a fragment.

Large clips: if the user cannot upload a file (size limit), ask for a Google
Drive link shared as "Anyone with the link" and fetch it with
`pip install gdown; python3 -m gdown "https://drive.google.com/uc?id=<ID>"`.

## Style (fixed, and deliberately different from the reference videos)

| element | Mishkat style |
|---|---|
| paper | ivory zar-afshan manuscript paper: laid lines, fibres, foxing, **gold flecks**, jadwal frame (gold band + lapis + red rules, corner rosettes) |
| dark backgrounds | lapis lazuli with gold 8-fold girih lattice; night sky with stars and lamp glow; floating gold motes |
| palette | lapis `#162852`, gold `#CAA24C`/`#EED082`, turquoise `#288484`, ink `#261A10`, red ink `#A0241C`, ivory `#F8EFD8` |
| fonts | Noto Sans Arabic Bold (subtitles: the owner chose it as plain and clear, over Reem Kufi), Reem Kufi Bold (icon labels, Kurdish titles), Aref Ruqaa (Arabic titles/names), Amiri / Amiri Quran (quotes / Arabic captions), KFGQPC Uthmanic Hafs (Qur'an: Madani mushaf) |
| subtitles | Noto Sans Arabic Bold on a rounded plate (translucent lapis with a double gold frame and end stars; ivory on paper), y ≈ 77 % H, max 2 lines; each word fades/rises in **when spoken** (no dimmed preview); keywords coloured + underline |
| icons | gold-rimmed cream medallions with flat illustrations, Kufi label below, appearing on the spoken word |
| branding | logo in a gold ring at the top right of every scene; outro with logo medallion, account name, social rows |
| ornaments | shamsa sunburst, khatam star, mihrab arch + mishkat lamp, hexagonal cartouches, star-row ornaments (**no straight divider lines**) |
| transitions | mihrab-arch iris with gold rim, rotating 8-point star iris, RTL page turn, golden light bloom, dissolve |
| motion | frame and background stay still (no push-in); ink-wipe reveals right-to-left, gentle lamp swing, counting numbers, icons pop in on their word |
| sound | narration only + soft synthesized whoosh (pans right→left), paper rustle, low stamp thud, air swell; **no music**; loudness −14 LUFS |

Do not reintroduce the reference videos' look: no beige cloudy parchment with
dark-green panels, no teal medallions in 8-point gold stars, no polaroids or
tilted paper tags, no chat bubbles, no typewriter text, no straight divider
lines, no dimmed-upcoming-word karaoke, no other channel's logo or handle.

## Reading text from an existing video (when the clip has burned-in subtitles)

Sample the subtitle band every ~0.5–1.5 s into labelled contact sheets and read
them (as was done for the reference clips):

```bash
python3 - <<'EOF'
import subprocess; from PIL import Image, ImageDraw
src="INPUT.mp4"; times=[i*0.8 for i in range(1, 180)]
crops=[]
for t in times:
    r=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',src,'-frames:v','1','-vf',
       'crop=iw:ih*0.15:0:ih*0.70,scale=540:-2','-f','image2pipe','-vcodec','png','-'],capture_output=True)
    if r.stdout:
        from io import BytesIO; crops.append((t, Image.open(BytesIO(r.stdout)).convert('RGB')))
# tile 3 per row with timestamps, 45 per sheet, then Read the sheets
EOF
```

Then write `chunks.json` (`[{"s":..,"e":..,"text":".."}]`) and run `align.py --chunks`.

## Troubleshooting

- Arabic letters disconnected / reversed → Pillow lacks raqm; the engine falls
  back to `arabic-reshaper` + `python-bidi` (install them).
- `transcribe.py` exit code 2 → no recogniser/network, or Sorani: ask for the script.
  For Badini, the message says which packages or hosts are missing.
- A render worker failed → run `--stills` at the failing time to see the traceback.
- Output too long/short → scene/outro times; total = max(audio end, outro end).
- Slow machine → `--res 720` for drafts; final at 1080.
