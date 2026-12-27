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
  pop in as they are spoken, real Clash Royale items (chests, lucky chests, Pass Royale,
  gold, wild cards, tower skins, emotes, cards, characters) from a bundled asset pack,
  falling gold coins, cards and emotes, reward/info cards with headers, word-by-word
  subtitles in dark pills, counting numbers, coin bursts, whip-slide transitions, game-UI
  sound effects and an outro with the user's account name.
---

# Royale Montage (مونتاژا کلاش ڕۆیاڵێ)

A procedural motion-graphics engine (Python + PIL + ffmpeg) that turns a narrated clip
into a fast, colourful, Clash Royale–style gaming video. You write a scene plan (JSON)
from the narration; the engine renders everything. Items on screen are real Clash
Royale images from the bundled pack (`assets/cr`, fan-content use), backgrounds are
official Clash Royale scene art (`assets/cr_bg`) moving slowly, emotes are animated
(`assets/cr_anim`). The user's own gameplay footage, screenshots and posters can be used
as backgrounds and panels.

Skill root: the folder containing this file (call it `$SK`). Scripts are in `$SK/scripts`.

## The user's standing preferences (from their feedback — always apply)

1. **Account:** the channel is **Janaral** (capital J — never "General"). Every video gets
   `"tag": "Janaral"` (name tag in the corner on every frame), `"account": "Janaral"` and the
   outro with their pages `@janaral_cr` on Instagram, YouTube and TikTok (`meta.socials`, below).
   Don't ask for the account again.
2. **Language:** video text and voice in **Sorani** (`"lang": "ckb"`) unless asked otherwise.
   The user writes in Badini: reply in Badini, **short** (they said long explanations are not
   needed) — what was done, what to check, one question at most.
3. **Look like real Clash Royale content:** official scene art backgrounds (default, a different
   one per scene), real game items, real animated emotes (`*_anim`: GIPHY stickers or the
   user's game recordings). No code-drawn icons or plain colour backgrounds unless asked.
4. **Emotes must move like in the game.** Prefer `*_anim` emotes; if the user sends a recording
   of an emote, reproduce exactly that motion, in colour (`emote_from_recording.py`).
5. **Subtitles:** everything said is subtitled in every scene: the whole phrase in a dark pill,
   the word being spoken in gold (`mode: "chunk"`, the default), timed exactly to the voice.
   Write Sorani with correct spelling (not the broken spelling of TTS apps).
6. **Voice:** if the user sends a voice (or a screen recording of a TTS app), use it and take
   the word times from it. If there is no voice, make the **Sorani AI voice** (`tts_ckb.py`) —
   the user asked for this. Music: the game's battle music, ducked under the voice.
7. **Prizes, numbers, rules** only from the user. If their message and their voice disagree,
   follow the voice and tell them in one line.
8. **Never reuse another creator's video** (e.g. Tryaz): no re-uploading, no removing or
   replacing their name/watermark. Offer an original video on the same topic instead (own
   script from the public facts, official art, Janaral branding) — the user accepted this.
9. User pictures of items: cut out the background (`cutout.py`, `--rect` for busy pictures),
   add reusable items to the pack. Prefer a clean wiki version of the same item if it exists.
   In-game screenshots of an event screen: crop the parts that match the narration (tokens
   per day, gifts, community star …) and show each as a `panel` `image` at that line.
10. Deliver MP4 (GIF only when asked). Remind once about the Supercell fan-content line and,
    when the AI voice is used, crediting the voice model.
11. Title logos (`make_logo.py`) stand alone: no tower or castle icon under them; centre the
    logo (`logo_y` ≈ 0.43) and leave out `icon`. In the user's Badini «قەسر» / «تەوەر» means a
    tower (castle), not text. Keep the dark subtitle pills.
12. Event explainers (rules, outcomes, "you vs opponent"): the user likes the plain **board
    look** best: `bg: "tiles"` on every scene, `board` scenes (gold title on top, items popping in
    as they are spoken), no particles (`"particles": 0`), one spoken word at a time in a
    gold-framed box (`"subtitles": {"mode": "word", "size": 66, "y": 0.80, "frame": true}`),
    outro on `tiles` too. Cover every rule with its numbers (tokens per day, what each choice
    gives, coal/shine, time-out) in the user's own words; when they send another creator's clip
    as the model, match the look and the points covered, never the creator's script or branding.
    **News / teaser explainers** (e.g. a Tryaz clip on a new teaser: «هەمی تشتا وزحی بکە، سورانی»): same board look on
    `tiles_blue` (the blue of such clips), my own structure (hook → each clue → each theory → the open mystery →
    «تۆ چی دەڵێیت؟» comment question), every point of the clip covered, theories said as theories («لەوانەیە»,
    «تیۆری»). Never the creator's footage, concept art or wording: official card art / renders, parts cut from
    them (feathered crops: Sparky's gold rings, plate, shot) and small drawn props only for teaser details no game
    art shows (a red eye behind a visor, steam, a glitch). A hero not yet in the pack (no art published yet):
    the normal render + a gold «هیرۆ» tag, never a made-up hero card. Ideas such as stun, shield, dash or
    "like peanuts" can be Noto emoji rendered to PNG (⚡ 🛡️ 💨 🥜) as board items.
    Naughty or Nice wording: the player *chooses* («خراپ هەڵدەبژێریت» / «باش هەڵدەبژێریت»),
    never «خراپ بیت» (be naughty).
13. **"Edit my game, normal, with a bit of comedy"** (the user's own battle recording, e.g.
    «ڤی گیمی ئێدێت کێ بەس نە ب ڤی ستایلی، هەما عادی… پجەک قشمەری»): do NOT use the animated
    montage look. Use `gameplay_edit.py` (below): the recording stays on screen at NORMAL
    speed — **no fast-forward / x8** («نەکە 8 زاید یەعنی سەریع»): boring parts are CUT
    (jump cuts with a whoosh, SpongeBob time cards "2 Hours Later" / "A Few Moments Later" over
    the big jumps), tower hits zoomed with a punch, grey freeze-frame zooms as gags (e.g. our
    HP + censor beeps 🤬, "Sudden Death" + kermit + "oh my god", the last HP + 👀 + suspense),
    a slow-motion replay of the winning moment. **All of it comedy** («بلا هەمی قشمەری بت»):
    a meme every 2–3 seconds from start to end. When the user says it is still not funny
    enough («گەلەک قشمەریا بکە تێدا، گەلەک بکەنی بن»), use the stronger edit grammar:
    "again! AGAIN!" rewinds of the best hit (⏪ + rewind sound, each repeat zoomed closer,
    the last one deep-fried with a bass-boosted vine boom), full-screen reaction cutaways
    (crying SpongeBob when our tower is hit, shocked Pikachu, laughing Squidward, coffin-dance
    cats on the kill), goofy music beds under the calm parts (Kevin MacLeod "Sneaky Snitch",
    "Fluffing a Duck", "Investigations", CC BY 4.0: credit them in the caption), the CR
    emotes with their sounds (laughing king + He He He Ha at the win, screaming king in a
    rage freeze), cartoon run/slip/bonk sounds on troop moves. **No Kurdish text at all** («ئاخڤتنێن کوردی هەمیا راکە») — only "GG", the
    x5 / 0.5x badges and @janaral_cr. The comedy is **real memes, many of them** («meme گەلەکا
    بینە»): a meme sound or meme clip every few seconds, each on the moment it fits
    (fahhh when our tower is hit, vine boom, bruh, huh + huh cat, emotional damage + sad hamster,
    oh no no no, He He He Ha (CR king) on our hits/win, airhorn on the kill, crying cat, side-eye
    monkey, vibing/typing cat in fast-forward, nervous cat in the countdown, happy cat at GG).
    Sounds: search and download from myinstants.com (`/en/search/?name=…`, files under
    `/media/sounds/`); clips: tenor.com search pages list `media.tenor.com/…AAAP1/….mp4`
    (swap to `AAAPo` for the bigger mp4). Download them per video into the work dir, never into
    the repo. Prefer animal/cartoon meme clips; nothing cruel (skip a "crying cat" with a noose).
    Plus emoji stickers/rain, the deal-with-it sunglasses, the red circle + arrow and CR emotes.
    **Every new game gets NEW memes** («مێمێ زێدەکە یێت جدید»): don't repeat the last video's
    set. Game 2 used e.g. among-us reveal + sus cat (opener), let him cook, MLG hitmarker,
    sheesh + pointing cat, minecraft "hmm", chipi chipi cat, boom headshot, yippee cat,
    "a few moments later" / "2000 years later" (SpongeBob cards, on fast-forward / +120 s),
    metal-gear "!", nani + shocked Pikachu, goofy horn, sad trombone + banana cat, Pedro raccoon,
    gigachad (x3 elixir), SpongeBob laugh, sad violin cat, Jeopardy music in the 10-1 countdown,
    "Mr Stark I don't feel so good" when the tiebreaker drains the towers, GTA "wasted" in the
    replay, coffin-dance cats on the kill, "Directed by Robert B. Weide" on the end card.

## What to collect before editing (ask once, briefly, in the user's language)

1. **The voice-over** (audio or a video with narration) — or none: the user may want a
   video **without a voice** (captions + game music only). Then ask only for the text.
2. **The narration text** — Whisper has no Kurdish, so for Kurdish always ask for the
   script (or read it from burned-in subtitles). `*word*` marks a keyword (gold).
3. Account: known (Janaral, @janaral_cr — see preferences); a logo image only if they send one.
   Never use another creator's name, handle or logo.
4. Optional: the user's **gameplay clips** (background footage), **images** (screenshots,
   giveaway posters, promo art of items — cut them out with `cutout.py`, see below), a
   **music** file. Without footage the engine uses its own animated backgrounds; without
   music it can use the game's music (`cr:battle`, `cr:menu`, `cr:loop`).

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

# 2a. No voice from the user? Make a Sorani AI voice-over (offline VITS model, exact word times):
#     pip install torch torchaudio torchcodec --index-url https://download.pytorch.org/whl/cpu
#     pip install coqui-tts
#     python3 $SK/scripts/tts_ckb.py --text script.txt -o $W --speed 1.12 --pause 0.3
#     -> $W/voice.wav + words.json + phrases.json (start of every line: put scene starts there,
#        ~0.2 s before). One phrase per line; spell names in Kurdish letters (no Latin);
#        digits are spelled out automatically. The voice is a male read-speech voice
#        (VITS Open Bible Central Kurdish, CC BY-SA 4.0): suggest crediting it in the caption.
# 2b. Voice made with a text-to-speech app and sent as a SCREEN RECORDING of the app?
#    Read the script off the screen (crop + upscale a frame), and take the phrase times from
#    the app's moving word highlight (track its colour box per frame, a new box = a new word),
#    or from the pauses in info.json (one phrase per speech segment). Then --chunks.
# 2. Word timings (pick one). No voice? write chunks.json with the pace you want
#    ([{"s":0,"e":1.5,"text":"..."}, ...], ~2.5 words/s) and use --chunks without --audio.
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

# GIF (only if the user asks for a GIF; silent, ~0.5 MB per second at 360 px)
ffmpeg -i $W/final.mp4 -vf "fps=12,scale=360:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=200:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" $W/final.gif
```

User pictures of items (promo art, screenshots with a plain or patterned background):
cut the item out and, if it is a reusable game item, add it to the pack:

```bash
python3 $SK/scripts/cutout.py pic.jpg -o $W/item.png                       # then "icon": "item.png"
python3 $SK/scripts/cutout.py pic.jpg -o $W/item.png --add-to-pack tower_lion_pair --kind tower
#   --tol 38 for busy/gradient backgrounds · --erase x0,y0,x1,y1 (fractions) to drop a logo or
#   watermark in a corner · --split to save each object separately
```
Look at the result on a coloured background before using it.

Title logos (the user wants key titles such as the event name or its dates to look like a
logo, not plain lines): `make_logo.py` builds a transparent PNG in the engine's own lettering,
then the hype scene pops it in with a light sweep (`"logo"`, `"lines": []`; the spoken words
stay in the subtitles):

```bash
python3 $SK/scripts/make_logo.py title --lines "ئێڤێنتێکی|نوێ!" --badge --ribbon "Naughty or Nice" --snow -o $W/logo_event.png
python3 $SK/scripts/make_logo.py title --lines "Naughty:red|or:gold@0.5|Nice?:green@1" --snow -o $W/logo_non.png
python3 $SK/scripts/make_logo.py calendar --month "دیسەمبەر" --days 14,25 --snow -o $W/logo_dates.png
#   a line is text[:palette][@scale] · --badge: the last line on a starburst (--badge-at side|corner)
#   --ribbon-colour red|green|blue|purple|gold · --cr-logo adds the Clash Royale logo on top (skip it
#   when the scene's icon already shows one) · --snow only for winter/Christmas videos
```
Look at it on the scene's background art before rendering.

### Gameplay edit (normal look + comedy) — `gameplay_edit.py`
```bash
# 1. Map the battle: contact sheets every 3 s; a per-second table of the clock and the four
#    tower HP labels (crop + upscale them) gives every hit; 4 fps sheets around each hit.
# 2. Write plan.json (format in the script's docstring): segments (all speed 1 — the user
#    does not want fast-forward — with gaps = jump cuts, "cut_sfx": "whoosh", "ff_badge": false;
#    mid-video {"hold", "at", "zoom": [cx, cy, z], "gray": true} meme freezes; a 0.5x
#    "replay": true of the win; a final "hold" with the end card), zooms on the tower being
#    hit (source px), "card" events (full-width time-card clip over a cut), events:
#    caption / sticker (CR emote, "emoji", or the user's "image") / rain / shades / circle /
#    sfx (boom sad scratch heart airhorn tada ding boing zip tapestop + pack sounds) /
#    shake / flash / punch. "at" is source time ("replay": true for the replay), "out" output time.
python3 $SK/scripts/gameplay_edit.py $W/plan.json --stills 2,30,60 --stills-dir $W/st   # look first
python3 $SK/scripts/gameplay_edit.py $W/plan.json -o $W/out.mp4   # ~1.6 s per second of video
```
A 5-minute battle comes out at about 2 minutes. Events inside a freeze use
`"hold_at": <the hold's at>, "off": seconds` instead of "at". A zoom that starts right after a
freeze must start a hair later (e.g. 305.47 for a hold at 305.45) or it covers the freeze.
Repeats: list the same short range again as its own segment with `"zoom": [cx, cy, z]`
(any segment can carry one) and time its events with `"seg": <segment index>, "off": s`.
`{"type": "fry", "dur": 0.7}` deep-fries the picture; plan-level `"music": [{"file", "at", "to",
"db": -17, "fade", "start"}]` loops a bed under the game (memes duck it too). Meme sounds: `{"type": "sfx", "file": "memes/x.mp3",
"db": -6, "duck": -10, "trim": [0, 2]}` (leading silence is cut, the game ducks under it); meme
clips: `{"type": "sticker", "video": "memes/x.mp4", "x", "y", "size": 320, "dur", "sfx": false}`
(white frame, rounded corners, loops). Plan-level `game_db` (-4) and `meme_db` (+4) keep memes
on top; the mix lands near -14 LUFS. To change only sounds: `--remux old.mp4 -o new.mp4` (seconds,
no re-render). Game audio is kept in pitch when fast, pitched down in slow motion.

Then sample 6–10 frames of the final video (ffmpeg -ss) and check: Kurdish shaped and
in the right order, nothing cut at the edges, captions not hidden by panels, account name
correct. Send the video to the user.

## Plan format (plan.json)

```json
{
  "meta": {"account": "Janaral", "tag": "Janaral", "lang": "ckb", "music": "cr:battle",
           "socials": [{"platform": "instagram", "handle": "janaral_cr"},
                       {"platform": "youtube", "handle": "janaral_cr"},
                       {"platform": "tiktok", "handle": "janaral_cr"}],
           "logo": null, "source_video": null, "clean_text": null, "tagline": null, "cta": null},
  "audio": "voice.wav",
  "words": "words.json",
  "keywords": ["زێڕ"],
  "subtitles": {"enabled": true, "mode": "chunk", "max_words": 4, "size": 56, "y": 0.80},
  # board look: {"mode": "word", "size": 66, "y": 0.80, "frame": true}  (gold-framed word box)
  "particles": 1.0,
  "scenes": [
    {"type": "hype", "start": 0.0, "bg": "cr:treasures_of_the_old_king", "icon": "pass_royale", "lines": ["15 پاس", "ڕۆیاڵ"]},
    {"type": "hype", "start": 1.6, "icon": "gold_crate_big", "lines": ["پتر_ژ 4 ملیۆن", "زێڕ"]},
    {"type": "hype", "start": 8.3, "bg": "rays", "icon": "chest_legendary", "transition": "zoom",
     "lines": ["مەزنترین", "گیڤئەوەی", "کلاش ڕۆیاڵێ"]},
    {"type": "panel", "start": 13.9, "header": "چاوا بەشدار ببی؟",
     "card": {"title": "4,250,000 زێڕ", "subtitle": "20 سەرکەفتی",
              "items": [{"icon": "gold_crate_big", "top": "5 سەرکەفتی", "label": "300,000"},
                        {"icon": "gold_crate", "top": "5 سەرکەفتی", "label": "250,000"}],
              "footer": {"title": "چاوا بەشدار ببی؟", "text": "کۆمێنتەکێ بنڤیسە و 2 هەڤالان تاگ بکە"}}},
    {"type": "panel", "start": 17.0, "header": "پۆستێ گیڤئەوەی", "image": "poster.jpg"},
    {"type": "count", "start": 24.4, "value": 1000, "suffix": "+", "icon": "chest_kinglegendary", "lines": ["هەمی خەلات"]},
    {"type": "clip", "start": 26.0, "bg": "footage", "header": "ل پرۆفایلێ من"},
    {"type": "outro", "start": 30.5, "end": 35.5}
  ]
}
```

`meta.tag`: the channel name tag shown in the top-right corner on every frame (gold-ringed
badge with an icon + white game-style label, a shine sweeps over it; hidden during the outro):
`"tag": {"text": "Janaral", "icon": "draw:crown", "pos": "right"}` (or just `"tag": "Janaral"`).
The user's account is **Janaral** (capital J — never "General") — use it for `account` and `tag` unless told otherwise.

`meta.socials`: the user's pages, shown at the end of the outro as app-style badges
(Instagram, YouTube, TikTok, Facebook, Telegram, Snapchat) with labels and one `@handle` pill.
The user's pages (always add them):
`"socials": [{"platform": "instagram", "handle": "janaral_cr"}, {"platform": "youtube", "handle": "janaral_cr"},
{"platform": "tiktok", "handle": "janaral_cr"}]` — instagram.com/janaral_cr · youtube.com/@janaral_cr ·
tiktok.com/@janaral_cr. Give the outro ≈ 5 s (`"end"` = start + 5) so all badges are seen.

`audio` may be left out (no voice): the video is then timed by `words.json` and the
scenes, and the music defaults to `cr:battle` (set `"music": "none"` for silence).
`music`: a file, `cr:battle` (game battle loop), `cr:menu`, `cr:loop`, or `none`;
`music_db` overrides the level (default −17 under a voice, −4 without).

Scenes are sorted and made contiguous (each ends where the next starts). Times are
absolute seconds on the voice timeline. Paths are relative to plan.json. An outro is
appended automatically after the voice when `meta.account` is set.

| type | use for | fields |
|---|---|---|
| `hype` (`prize`) | prize lists, hooks, announcements, punch lines | `icon`, `lines` (1–3), `header`, `icon_y` (0.29), `icon_size` (0.44 W), `icon_at`, `burst` (coin burst, default on), `y` (caption centre), `logo` (PNG from `make_logo.py`, with `logo_y` 0.27, `logo_size` 0.9 W, `logo_h` 0.34 H, `logo_at`; move the icon down to `icon_y` ≈ 0.6) |
| `panel` (`card`) | "how to enter", rules, tasks, reward tables, screenshots | `header`, and either `image` (user screenshot/poster, framed) or `card` (built info card: `title`, `subtitle`, `items` [`icon`, `top`, `label`, `at`, `pal`], `footer` {`title`, `text`}, `accent` green/gold/blue/red); subtitles on |
| `count` (`number`) | big numbers (gold, trophies, winners) | `value`, `from`, `count` (s), `prefix`, `suffix`, `decimals`, `icon` (default gold crate), `lines` |
| `clip` (`footage`) | the user's gameplay at full screen | `header`, `lines`; subtitles on unless `lines` given |
| `board` | rules and outcomes, "you vs opponent", tokens, percentages (the plain look) | `header` (gold, `header_y` 0.155), `header2` (second line, `header2_pal`), `y` (items centre, 0.46), `rtl` (default true: first item on the right), `gap`, `items` [each one of `icon` (pack name or PNG), `text` (big number/word, `pal`), `draw: "x"` (red X), `image` (framed screenshot); plus `size` (W fraction), `row`, `at` (s into the scene), `tag` {`text`, `pal` green/red/blue/gold/purple} above, `label` (+`label_pal`, `label_size`) under]; defaults: no blur, no dim, subtitles on |
| `outro` | closing | from `meta`: `account`, `handle`, `socials`, `logo`, `tagline`, `cta` (default «فۆڵۆو بکە!» in Sorani); `avatar_icon` when there is no logo (default `draw:crown`, same as the tag); default bg `cr:royales_9th_birthday` dimmed; give it `"end"` = start + 5 |

**Clash Royale scene art backgrounds (preferred — the user wants the videos to look like
real Clash Royale content):** `bg: "cr:<name>"` uses official season loading-screen art from
`assets/cr_bg` with a slow push-in and drift: `treasures_of_the_old_king` (King statue on a
mountain of gold), `goblin_world` (golden pyramid), `goblins_gambit`, `the_heist`, `fight_night`,
`siege_and_swish`, `stone_cold`, `khaos`, `midnight_mischief`, `honor_and_exile`, `the_undead_march`,
`evolution_origins`, `10th_anniversary`, `royales_9th_birthday` (all characters + logo, good for the
outro), `industrious_goblin`, `back_to_drool`, `balloon_festival`, `bone_pit`, `chill_beach`,
`clash_a_rama`, `cozy_clashmas`, `dress_to_empress`, `explosive_valentine`, `fire_and_ice`,
`minion_academy`, `muskets_at_dawn`, `naughty_or_nice`, `rock_and_rule`, `runic_mountain`,
`when_hogs_fly`. Use a different one per scene, matching the topic (gold → treasures / goblin
world, battles → fight night / siege, sad → undead march). Panels blur and dim it.
Never use another creator's video as the background; the user's own recordings are fine
(their battles, replays from Battle Log / TV Royale, the official trailers). Google Drive links
download with `curl -L "https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t"`.

Common fields: `bg` (`cr:<scene art>` · `vault` warm gold treasury · `arena` royal blue ·
`purple` magic · `dark` · `tiles` brown quilted diamonds (board look) · `tiles_blue` the same in royal blue (news / teaser / leak explainers) · `rays` turning sunburst · `footage` · or an image path), `video` (per-scene
footage file), `src_start` (time in the footage; default = synced to the timeline),
`speed` (0.6 = slow motion for a key moment), `crop` ([x0, y0, x1, y1] fractions of the
source: zoom into the action and cut off the game UI — for a 1080x2340 phone recording of a
battle, a 9:16 box around the fight such as `[0.037, 0.227, 0.63, 0.713]`; with `"y": 0.2` the
caption lines sit at the top, out of the action), `clean` ([y0, y1] band, fraction of height,
where burned-in captions of the source clip are inpainted away), `blur`, `dim`, `zoom`, `transition` (`slide` default ·
`slide_left` · `zoom` · `pop` · `flash` · `cut`), `tdur` (0.32), `subs`, `particles`
(false to hide coins/cards). With `meta.source_video` set, scenes default to `bg: footage`
(panels blur and dim it).

### Icons = real Clash Royale items (asset pack)

`assets/cr/` holds ~150 Clash Royale game images (list + sizes in `assets/cr/manifest.json`).
Use them by name for `icon`, card `items[].icon`, `avatar_icon` (outro). Floating particles
are the game's gold coins, cards and emotes; bursts throw gold and gems.

| group | names |
|---|---|
| from the user | `pass_royale_ticket` (ticket with "PASS ROYALE" — also for the Diamond Pass), `gold_crate_logo` (gold crate + CR badge), `gold_crate_hd` (big gold crate), `cr_party_king` (party barrel tower + King + Clash Royale logo — for "Clash Royale" / big announcements), `tower_lion_pair` (golden lion tower skin), `tower_crystal_pair` (purple crystal tower skin), `tower_snowman` (Freezey the Snowman), `emote_king_chess` (King sweeping pawns), `emote_archer_headband`, `emote_hog_santa`, `emote_goblin_grinch`, `emote_king_chess_piece` |
| rewards | `pass_royale` (gold ticket), `pass_royale_logo`, `gold` (coin, small), `gold_crate_small` · `gold_crate` · `gold_crate_big` (piles of gold — use these for "X gold"), `magic_coin`, `gem_icon` (small), `golden_elixir`, `book_of_books`, `evo_shard`, `banner_token`, `lucky_drop`, `trophy`, `goblin_trophy`, `wild_common` `wild_rare` `wild_epic` `wild_legendary` `wild_champion` `wild_elite`, `token_common` `token_rare` `token_epic` `token_legendary`, `hero_box` (gold hero gem on a stone box — "hero" / the hero symbol), `hero_coin` |
| chests | `lucky_chest`, `lucky_chest_magic`, `lucky_chest_frost`, `lucky_chest_phantom`, `lucky_chest_triple`, `chest_wooden`, `chest_silver`, `chest_gold`, `chest_magical`, `chest_giant`, `chest_epic`, `chest_legendary`, `chest_supermagical`, `chest_lightning`, `chest_megalightning`, `chest_king`, `chest_kinglegendary`, `chest_kings`, `chest_crown`, `chest_royalwild`, `chest_fortune` |
| tower skins | `tower_crown`, `tower_king_blue`, `tower_king_red`, `tower_princess`, `tower_fortress`, `tower_furnace`, `tower_bouncy_bastille`, `tower_camouflage`, `tower_lunar_lantern`, `tower_shark_tank`, `tower_clashmas`, `tower_rock`, `tower_logendary`, `tower_barebones` |
| emotes | `emote_king_laugh` (Hi Hi Hi Ha), `emote_king_gg`, `emote_king_think` (thinking), `emote_king_rocket`, `emote_king_cry`, `emote_king_scream`, `emote_king_angry` (GRRR), `emote_king_lol`, `emote_baby_dragon_yawn`, `emote_barbarian_scream`, `emote_goblin_cry`, `emote_hog_flex`, `emote_hog_kiss`, `emote_mega_knight_thumbs`, `emote_pekka_balloons`, `emote_princess_shush`, `emote_skeleton_dance` |
| cards | `card_<name>`: knight, archers, giant, musketeer, mini_pekka, fireball, arrows, hog_rider, valkyrie, baby_dragon, prince, witch, skeleton_army, pekka, balloon, wizard, golem, goblin_barrel, mega_knight, electro_wizard, princess, miner, the_log, ice_wizard, lava_hound, sparky, inferno_dragon, royal_giant, zap, goblin_gang, bandit, night_witch, lumberjack, magic_archer, ram_rider, royal_ghost, golden_knight, archer_queen, skeleton_king, mighty_miner, monk, little_prince, goblinstein, boss_bandit, electro_giant, firecracker, sparky, zappies, goblin_machine, knight_hero (hero card frame) |
| characters | `chr_<name>` (3D renders): knight, archers, giant, musketeer, mini_pekka, hog_rider, valkyrie, baby_dragon, prince, witch, pekka, wizard, mega_knight, electro_wizard, princess, miner, royal_giant, bandit, goblins, barbarians, bowler, ice_spirit, lumberjack, night_witch, magic_archer, sparky (with its electric shot), zappies, goblin_machine; `chr_zappies_big` (three Zappies) |

**Real emote animations from a screen recording.** If the user sends a recording of an
emote playing in the game (Collection → Emotes, the emote selected), build its animation
and use the emote as usual — the engine then plays the recorded motion, coloured:

```bash
ffmpeg -ss 1 -i rec.mp4 -frames:v 1 frame.png          # find the emote tile (x, y, w, h) on a frame
python3 $SK/scripts/emote_from_recording.py rec.mp4 --box 0,1195,300,214 \
    --name emote_mega_knight_thumbs_anim --preview $W/emote.jpg    # LOOK at the preview
```
Emotes not owned are grey in the Collection; the script keys out the blue tile, finds one
loop (it starts on the empty bubble) and re-colours by region (skin, blue sleeves, pink
impact lines; `--colors skin=#…,sleeve=#…,lines=#…`, `--gray` to keep grey). The pack has
`emote_mega_knight_thumbs_anim` (4 s loop). Give the scene ≥ 4 s so the whole move plays.

**Animated emotes from GIPHY (best — real in-game motion, transparent):** the pack has 25
(`examples/giphy_emotes.txt`): `emote_goblin_laugh_anim`, `emote_goblin_cool_anim` (sunglasses),
`emote_goblin_fine_anim` (on fire), `emote_goblin_smirk_anim`, `emote_goblin_cry_anim`,
`emote_king_laugh_big_anim`, `emote_king_cry_anim`, `emote_king_tears_anim`, `emote_king_hmm_anim`,
`emote_king_happy_anim`, `emote_king_crown_anim`, `emote_king_thumbs_anim`, `emote_king_trophy_anim`,
`emote_king_gray_anim`, `emote_barbarian_laugh_anim`, `emote_barbarian_wink_anim`,
`emote_barbarian_hype_anim` (hands up), `emote_barbarian_scream_anim`, `emote_barbarian_king_anim`,
`emote_hog_confused_anim`, `emote_skeleton_love_anim`, `emote_skeleton_sword_anim`,
`emote_princess_sad_anim`, `emote_sad_cry_anim`, `cr_logo_anim` (animated Clash Royale logo).
A still emote with an `_anim` twin (`emote_goblin_cry`, `emote_king_cry`, `emote_barbarian_scream`)
plays the animation automatically. More: find sticker ids on giphy.com (the pages block scripts —
use a web fetch), then `python3 $SK/scripts/fetch_giphy.py <id> --as emote_<what>_anim`.

**Emotes move.** Any `emote_*` icon is animated automatically (hop, squash-and-stretch,
wiggle). Emotes listed in `scripts/royale/anim.py` → `EMOTE_PARTS` also move a part and play
the game's entrance: `emote_mega_knight_thumbs` (empty bubble pops → Mega Knight pops in →
the thumbs-up hand pumps and the pink lines flash, as in the game) and `emote_hog_flex`.
To animate another emote the same way, add an entry (moving part as `poly` + `pivot`,
`angle`, `period`, and `intro` with the bubble box) after looking at the emote on a grid;
a screen recording of the emote in the game is the best guide to its motion. Per scene:
`"anim": "float"` turns it off, `"part": {...}` overrides the moving part.

Short aliases also work: `chest`, `chest:wood|purple|gold|blue|legendary`, `coins` (gold
crate), `coin`, `crown`/`badge`/`pass` (Pass Royale), `trophy`, `gift` (lucky drop),
`lucky`, `card:<name>`. `draw:<icon>` gives the old code-drawn icons (`draw:chest`,
`draw:gem:green`, `draw:star`, …); `gem` and `star` are drawn (the game's gem icon is tiny).
A PNG path uses the user's own image (screenshots of new emotes/skins they own).

Missing item (a new card, emote, skin, arena)? Fetch it into the pack, then use its name:

```bash
python3 $SK/scripts/fetch_cr_assets.py --search "hog rider emote"        # find wiki file names
python3 $SK/scripts/fetch_cr_assets.py --wiki "Hog_Rider_Think.png" --as emote_hog_think --kind emote
python3 $SK/scripts/fetch_cr_assets.py --card goblin_machine              # card art (RoyaleAPI)
python3 $SK/scripts/fetch_cr_assets.py --card goblin_machine --chr        # 3D render, if it exists
python3 $SK/scripts/fetch_cr_assets.py --pack                             # rebuild the whole pack
```

Sources: clashroyale.fandom.com (file API) and RoyaleAPI's asset repo/CDN. The images
are Supercell's and are used under Supercell's Fan Content Policy: the videos are
unofficial fan content. Remind the user (once) to put this line in the post caption:
"This content is not affiliated with, endorsed, sponsored, or specifically approved by
Supercell and Supercell is not responsible for it." Never use another creator's videos,
logo or handle.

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
  in the reference) or the whole phrase with the word being spoken in gold (`mode: "chunk"`,
  `max_words` 4, `y` 0.80) — the user prefers **chunk mode in every scene** (set `"subs": true`
  on each scene) so everything said is subtitled. Mark phrase starts with `"br": true` in
  words.json (or `|` in the script) so phrases split where the speaker pauses.
  `*keyword*` words are gold.
- Timing must match the voice exactly: prefer real word times (a recogniser for en/ar, or a
  TTS app's word highlight) over `align.py` spreading; check a few stills against the audio.

## Directing the edit (from the reference style)

- **Hook / prize list:** one `hype` scene per spoken phrase, 1.3–2.5 s each, the real
  item for each prize (Pass Royale → `pass_royale`, gold → `gold_crate_big`, lucky chests
  → `lucky_chest*`, emotes → an `emote_*`, tower skins → a `tower_*`, wild cards →
  `wild_*`, a card or troop → `card_*` / `chr_*`, winners → `trophy` or `chr_*`).
  Leave `bg` out (scene art is picked automatically, a different one per scene) or choose a
  `cr:` art that fits the line (gold → `treasures_of_the_old_king` / `goblin_world`, battle →
  `fight_night` / `siege_and_swish`, sad → `the_undead_march`, evolution → `evolution_origins`).
- **Big announcement** ("biggest giveaway", "new update"): `hype` with a bright scene art
  (or `bg: rays`), `cr_party_king` / `chest_legendary` / a `chr_*` render, `transition: zoom`.
- **Reactions** ("not happy", "nothing!", "LOL"): an animated emote (`emote_*_anim`) as the icon.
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
| backgrounds | official Clash Royale scene art (default, slow push-in + drift, slightly dimmed), or the user's footage; code-drawn gold treasury / royal-blue arena / purple / sunburst rays only on request; blurred + dimmed behind panels |
| branding | "Janaral" name tag (gold-ringed crown badge + white label, shine sweep) in the top-right corner of every scene; outro with crown badge, name and Instagram / YouTube / TikTok badges + @janaral_cr |
| items | real Clash Royale images (assets/cr) with a warm glow, popping in with a wobble, then bobbing |
| particles | falling, spinning game gold coins plus floating cards and emotes in three depth layers (big blurred ones only at the edges); bursts of gold and gems |
| cards | navy panel, gold rim, gold title, white sub-labels, icons in a grid (right-to-left for Kurdish/Arabic), footer box with a green outline |
| subtitles | the whole phrase (≤ 4 words) in white Kufi in a dark rounded pill at 80 % height, the spoken word gold, in every scene (outro excepted) |
| sound | voice + the game's own UI sounds (assets/cr_audio: click pops, card fly-in, swipe, gold, chest land, count, achievement) with synthesized fallbacks; game music or the user's music, ducked under speech; −14 LUFS |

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
Game images in `assets/cr` © Supercell, used under its Fan Content Policy (see `assets/cr/NOTICE.txt`).
