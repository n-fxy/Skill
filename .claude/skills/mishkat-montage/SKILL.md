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
  gold Qur'an verses, illuminated quote cards, word-by-word Naskh subtitles,
  Islamic-geometry transitions, NO music (narration + soft paper/air SFX only),
  and an outro with the account name given for that clip. Arabic and Kurdish
  (Badini/Sorani) supported.
---

# Mishkat Montage (مونتاج مِشكاة)

A procedural motion-graphics engine (Python + PIL + ffmpeg) that turns a narrated
clip into an animated, Islamic-styled vertical video. You write a scene plan
(JSON) from the narration; the engine renders everything. No external assets,
no AI images, no music.

Skill root: the folder containing this file (call it `$SK`). Scripts are in `$SK/scripts`.

## What to collect before editing (ask once, briefly, in the user's language)

1. **The clip** (video or audio with narration). Required.
2. **Account name** for the outro (and handle, e.g. `@name`). The user said they
   will send it with every clip; if missing, ask. Never use another channel's
   name or logo. Optional: a logo image (shown inside the outro medallion).
3. **The narration text** if it cannot be transcribed (Kurdish is never
   supported by Whisper; in a locked-down network no recogniser works). Ask for
   the script; `*word*` marks a keyword. If the clip already has burned-in
   subtitles, you may read them from frames instead (see "Reading text from an
   existing video").

Do not ask about style choices: the style below is fixed. Default output 1080x1920, 30 fps.

## Workflow

```bash
SK=~/.claude/skills/mishkat-montage            # or wherever this skill lives
pip install -q fonttools arabic-reshaper python-bidi 2>/dev/null   # small helpers
W=work_<name>; mkdir -p $W

# 1. Inspect the clip: voice.wav, info.json (speech segments, pauses, is_static), contact.jpg
python3 $SK/scripts/prep.py INPUT.mp4 -o $W
#    -> Read $W/contact.jpg to see the footage. If is_static=false and the footage
#       matters (a speaker, b-roll), use `footage` scenes; else pure motion graphics.

# 2. Word timings for the subtitles (pick one)
python3 $SK/scripts/transcribe.py $W/voice.wav -o $W/words.json --lang ar   # Arabic etc., if a model can load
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
```

Then sample 6–10 frames of the final video (ffmpeg -ss) and check: text inside
the frame, nothing overlapping the subtitles (y ≈ 0.70–0.82 H), Kurdish/Arabic
shaped correctly, account name correct. Send the video to the user.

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
    {"type": "outro", "start": 52.3}
  ]
}
```

Rules the engine applies: scenes are sorted and made contiguous (each ends where
the next starts; last ends at audio end, or an outro is appended automatically
when `meta.account` is set). Times are absolute seconds on the narration
timeline. Paths are relative to plan.json.

Scene types (all fields optional except those in the example):

| type | use for | notes |
|---|---|---|
| `title` | opening hook | shamsa medallion + gold title + cartouche subtitle. Set `"subs": false` if the title repeats the first sentence |
| `basmala` | optional opener | `text` overrides the basmala |
| `verse` | Qur'an | Amiri Quran in gold over a turning khatam star; `ayah_num` adds ۝; `reveal` = recitation window; `words` = one start time per word → each word is written in as it is recited and the word being recited glows; `cy`, `size`, `line_h` |
| `recite` / `tilawa` | Qur'an recitation with the reciter on screen | reciter footage (`src`, `src_start`) in a mihrab arch at the top, the verse below written word by word (`words`, `ayah_num`, `ref`); arch `w`/`h`/`cy` |
| `quote` / `hadith` | sayings, fatwas, hadith | manuscript leaf + illuminated headpiece (`speaker`), ink-wipe reveal, `source` in red ink |
| `name` / `person` | scholars, people, places | mihrab arch with hanging lamp; `epithet`, `dates`, `note`, `image` (portrait in a gold ring) |
| `number` | years, counts | counts up (`count_from`, `count:false`), `unit` in a cartouche, `caption` |
| `points` | lists, comparisons, sources | up to 5 cartouches; per item `at`, `mark:"check"`, `strike_at` |
| `text` / `heading` | key phrase | big calligraphy (Ruqaa for Arabic, Amiri for Kurdish), `caption`, `size` |
| `footage` | the user's own video | `frame:"arch"` (window on paper/lapis) or `"full"`; synced to the timeline (`src_start`, `speed`) |
| `image` | a still the user gave | arch window, Ken Burns, warm grade |
| `outro` | closing | account name, `@handle`, optional `logo`, `tagline`; fades to lapis |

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
2. Take the exact text from the mushaf, never from the transcript or memory:
   `curl -s https://api.alquran.cloud/v1/surah/<n>/quran-uthmani`. Cut each
   scene's phrase out of that text by token counts (waqf signs count as tokens);
   assert that the phrases joined equal the recited span of the mushaf text.
3. One scene per breath / waqf phrase (3–11 s); `ayah_num` on the phrase that
   ends an ayah; `ref` = "سورة … · الآية …". Alternate `recite` (reciter in the
   arch) with `verse` scenes on night / lapis / paper.
4. Word times: Whisper starts, moved to the next speech onset when they fall in
   a pause; drop words Whisper invents (e.g. a split tanween). Scene start about
   0.4 s before its first word.
5. Footage: pre-crop with ffmpeg to a clean region (no channel logos, lower
   thirds, black bars, phone notifications), upscale with lanczos + light
   unsharp, and pass it as `src`. A segment spoiled by a notification gets a
   `verse` scene instead of footage.
6. Optional title (`title` with the sura name and reciter) over a short silence
   prepended to the audio; shift all times by that offset.
7. Render with `--no-sfx`: nothing but the recitation over the Qur'an.

Large clips: if the user cannot upload a file (size limit), ask for a Google
Drive link shared as "Anyone with the link" and fetch it with
`pip install gdown; python3 -m gdown "https://drive.google.com/uc?id=<ID>"`.

## Style (fixed, and deliberately different from the reference videos)

| element | Mishkat style |
|---|---|
| paper | ivory zar-afshan manuscript paper: laid lines, fibres, foxing, **gold flecks**, jadwal frame (gold band + lapis + red rules, corner rosettes) |
| dark backgrounds | lapis lazuli with gold 8-fold girih lattice; night sky with stars and lamp glow; floating gold motes |
| palette | lapis `#162852`, gold `#CAA24C`/`#EED082`, turquoise `#288484`, ink `#261A10`, red ink `#A0241C`, ivory `#F8EFD8` |
| fonts | Noto Naskh Bold (subtitles), Aref Ruqaa (Arabic titles/names), Amiri / Amiri Quran (quotes / verses), Reem Kufi (labels) |
| subtitles | Naskh, y ≈ 75 % H, max 2 lines; each word fades/rises in **when spoken** (no dimmed preview); keywords coloured + underline; ink on paper, ivory on dark |
| ornaments | shamsa sunburst, khatam star, mihrab arch + mishkat lamp, hexagonal cartouches, star-row ornaments (**no straight divider lines**) |
| transitions | mihrab-arch iris with gold rim, rotating 8-point star iris, RTL page turn, golden light bloom, dissolve |
| motion | slow push-in on every scene, ink-wipe reveals right-to-left, gentle lamp swing, counting numbers |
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
- `transcribe.py` exit code 2 → no recogniser/network or Kurdish: ask for the script.
- A render worker failed → run `--stills` at the failing time to see the traceback.
- Output too long/short → scene/outro times; total = max(audio end, outro end).
- Slow machine → `--res 720` for drafts; final at 1080.
