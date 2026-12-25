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
#    flags: --res 720 (draft) · --no-sfx · --sfx-level (default -16: the owner asked three times
#    for quieter effects, «دەنگێن ئەفێکتا کێم بکە», the third time on clip 1217 at -10:
#    «بەس مانە من گوتبی پجەک دەنگێ ئڤێکتا کێمکە»; go lower, never louder) · --denoise · --from/--to

# 5b. Speaker on screen: clean portrait for the opening name card
python3 $SK/scripts/portrait.py INPUT.mp4 -o $W/portrait.jpg   # then check portrait_cands.jpg

# 6. Instagram cover (send it with the video)
python3 $SK/scripts/cover.py $W/cover.json -o $W/cover.jpg   # also writes cover_grid.jpg
```

Then sample 6–10 frames of the final video (ffmpeg -ss) and check: text inside
the frame, nothing overlapping the subtitles (y ≈ 0.70–0.82 H), Kurdish/Arabic
shaped correctly, account name correct.

**7. Fresh-eyes review (every clip, before sending; owner's request).** Start the
`clip-reviewer` subagent (Agent tool, `subagent_type: "clip-reviewer"`) and give it only
the absolute paths of `final.mp4`, `caption.txt` and `cover.jpg`. Do not pass plan.json,
words.json, the narration or what you intended: it must see the clip as a stranger does.
If the agent type is not available, run `scripts/review_prep.py final.mp4 -o $W/review`
and do the review yourself from `.claude/agents/clip-reviewer.md`, judging only the images.
Fix every `fix first` item the house rules allow (re-render only what changed); where a
finding conflicts with a house rule, the house rule wins. Then send the video, cover and
caption, with one short Badini line on what the review caught and what you fixed.

## House rules (from the channel owner; they override the defaults below)

0. **Default look: "Archive" (کاغەزا کەڤن), for every video.** Set `meta.style` to
   `"archive"` and leave `bg` unset (or `"archive"`) on all scenes except the outro
   (lapis). This gives an aged **lapis-blue** paper board (gold flecks, gold girih
   watermark, dark navy edges; the owner rejected the reference's brown board as
   "theirs"); `icon`/`pair` become vintage cut-out cards that drop in and get pinned,
   with a hanging red cartouche tag for the label (it hangs to the side as always; a long tag is pushed in so the frame never cuts it); `strike_at` becomes a red-ink brush X;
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
   **Animate what he talks about (owner, 25 Dec 2026: «هەر گاڤا سەیدا بەحسێ چ دکەت
   ئەنیمەیشنی ئێکسەر دروست بکە… ج ئاخڤتن تێن گوتنێ بکە ئەنیمەیشن»).** In every clip,
   whenever the teacher talks about a thing or tells a moment, show it as an animated
   `story` picture right at that word, not only a still icon. Use the stories in
   `story.py`; when none fits, draw a new one for that clip (no people, see "Animated
   story scenes"), check it with stills, and keep it in `STORIES` for later clips. You
   choose what to animate; the owner leaves it to you and does not want to be asked.
   Keep `icon`/`pair` for quick lists of several things and for `strike_at`.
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
   **A clip that shows the channel's teachers gets a team cover the owner can pin** (owner,
   21 Dec 2026: «هەمی سەیدایان بکێ تێدا… دێ پینکم»): every teacher as a round portrait
   with a gold rim around the logo shamsa, his name on a red plate under it, in clip
   order from the top, the title «سەیدایێن گروپێ پاوان» above. Take the faces from each
   teacher's own clip and check the 4:5 grid crop. **Every face must look nice** (owner circled
   five faces: «لاو دەینە»): eyes on the camera, mouth closed, calm, not mid-word or
   looking down or away. Score frames with a face detector (frontal symmetry, open eyes,
   sharpness), then check the best ones ±0.6 s around them by eye.
   **Never leave a teacher out** (owner deleted the posted reel because «م. خلات مصطفى» was
   missing): before rendering, list every teacher the clip will show and ask the owner
   once whether anyone is missing; ask for his clip when there is none in the work folders.
   **Caption too, every time** (owner: "the caption you wrote, make it every time"). With
   the video and cover, send a ready-to-paste post caption in Badini, in a code block, and
   save it as `caption.txt` in the work folder:
   - Line 1 is a curiosity question about the topic, ending with 🤍 (e.g. «کێ بوو ئەو
     زەلامێ ئیسلام ب وی ئاشکرا بووی؟ 🤍»).
   - The key quote, exactly as the speaker says it (Arabic in «»), with who said it.
   - «🎙 ماموستا …» with the speaker's name from the name card.
   - A question that invites comments, ending «👇».
   - «سەیڤ بکە و بۆ هەڤالێن خۆ فرێکە.»
   - 4–5 relevant hashtags: #ئیسلام, one or two for the topic, #بادینی, #زاخو. Never #دهۆک
     (owner, 25 Dec: «هاشتاکێ دوهوکێ راکە بو هەرجار… بکە زاخو»; spell it #زاخو as they do).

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
   `text_role: "label_bold"`, `text_at` = seconds after the scene starts, not the absolute time). The owner asked for a picture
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
   Keep the card on screen until his first concrete word. **When his footage is in the
   video, skip the separate name scene** and put the name as a small tag on his first
   footage card after the hook (`footage` `"name": "ماموستا …"`, optional `name_at`); see
   rule 16.
14. **Fillers** («هە»، «ئە») and breaths need no subtitle; every real word does.
15. **Working with the owner:** keep messages short and few questions. Send a contact
   sheet, then the video. When you need something (text, one word), ask for exactly
   that. A clips session is only for clips (owner: «ئەڤە جهێ کلیپێت مەیە»): do no
   app or website work there; that work belongs in its own session.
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

   **Second Reel (Talha, 71 s, teacher footage, hook «خەتا سۆر»)** had better numbers than
   the first: skip rate 59.7 % (was 81 %), 11 s average watch time (was 4 s), and likes,
   saves and reposts above the account's usual. But reach stayed low: its share rate was
   below usual, 80 % of views came from followers' feed, and 2.5 % from the Reels tab.
   Half the viewers left within 2 s, 80 % within 8 s, and about 5 % reached the end.
   The owner said to apply these lessons from the next clip on (بو کلیپا بێت):
   - **Hook with a picture, not an idea.** Pick the line a stranger can see in their head
     and feel, e.g. «دڤیا ئەو بهێتە کوشتن و ستریەک ژی نەچت پێ پێغەمبەری دا ﷺ», rather
     than an abstract phrase like «خەتا سۆرن». The hook title is a clear question that
     names the subject, built from his words only, e.g. «کێ خوە دا بەر پێغەمبەری ﷺ؟».
   - **First frame: the speaker looking up, at the camera or the audience,** never
     reading with his head down. Choose a hook line where he does this, or start the
     footage at such a frame.
   - **Nothing slow after the hook.** No separate name scene (use the name tag, rule 13).
     Cut introductory lines like «هندەک فەیدێت کێم ل سەر حەیاتا وی…» and go straight to
     the first concrete point.
   - **35–45 s is the main version.** Choose the strongest passage. When a clip is longer,
     deliver the short cut as the main video and offer the full one.
   - **…but the owner's words decide the length.** Clip 1215: the owner said «دەسپێکێ ئەد
     بێشم زێدەیە» (the beginning is extra). I cut the beginning and also stopped after the
     story at 42 s. The owner answered «هەمی تشتا بکە تێدا کا ج تێدا نە هەمی داخل بکە»
     (put everything in that clip into it). So when the owner names a part to cut, cut only
     that part and keep the rest. When the owner asks for everything, keep every complete
     sentence. Drop only the phone/player screen and a half sentence cut off at the very
     start or end (rule 10). Still open with the cold-open hook.
   - **Don't answer the hook early.** When the hook is a question («بەحسێ کێ شەش جارا د
     قورئانێ دا هاتیە؟») and the end answers it («ئەو ئێکە کییە؟ ئەبو بەکرە.»), cut the lines
     that give the answer before the end (clip 1217: the Arabic reading and its translation
     at the start, and «شەش جارا بەحسێ ئەبو بەکری بێ کرن» in the middle). If the clip
     itself opens on the hook line, start there and skip the cold-open copy.
   - **A story the speaker calls weak (دەعیف).** Always keep his verdict in the cut. Never
     state the story as fact in the title, on the cover or in the caption. Ask it as a
     question instead, and put his verdict in the caption. Clip 1219 (Abu Ubayda, the helmet
     rings) did this: the title was «ب دەڤێ خوە دەرێخستن…\nئەڤ ڕیوایەتە سەحیحە؟» and the
     caption quoted «سەنەدا ڤێ مەسەلێ… دەعیفە». The hook title must also stay clear of the
     logo, at about 19–20 letters per line at size 60.
   - **The picture must match the sentence it sits on.** Owner, clip 1219: «ئەو لوگۆیێ وێ ڕستێ دگەل ئاخڤتنێ نائێت، لوگۆیەکێ دی دگەل ئاخڤتنێ بیت». The medal under «فەدائیلێت وی گەلەکن» (his virtues are many) did not fit, so it became the `virtues` scroll. Before rendering, read each icon card next to its sentence and ask whether a viewer would link the two at once; a modern award, a generic symbol or a near-miss gets redrawn. "Logo" (لوگۆ) is how the owner names an icon card; when the owner says the logo does not fit the speech, change the picture and leave the tag where it was.
   - **End on the most shareable line** (a short, quotable verdict such as «پێغەمبەر ﷺ و
     سەحابی خەتا سۆرن»), so the last thing people hear is worth sending on.
   - **When to post.** The owner's Instagram audience data (Dec 2026, GMT+3, Duhok time) shows
     followers are most active from 6 PM to midnight, with 6–9 PM and 9 PM–12 AM equally high.
     The best days are Tuesday and Wednesday, 6–9 PM. When delivering a clip, suggest posting
     early in that window (about 6:30–7:30 PM) so the first hours fall in the peak, and the
     strongest clips on Tuesday or Wednesday evening.
   - **Followers vs strangers (data of 16 Dec 2026, account ~1,019 followers).** Each reel
     reaches about 100–150 followers. A reel grows only when Instagram also shows it to
     non-followers.
     - The two Umar reels were pushed to strangers:
       - 5 Dec: reach 1,216, of which 918 non-followers.
       - 12 Dec: reach 1,286, of which 1,048 non-followers.
     - Uthman (15 Dec, reach 132, 49 non-followers), Talha and the Qur'an reel were not.
     - The people who did see the Uthman reel watched longer than the Umar reel's viewers
       (11.6 s vs 3.1 s on average) and skipped less (71 % vs 85 %). So a low reach is not a
       sign of a bad edit. A high skip rate partly comes from strangers in the audience.
     - Things common to the pushed reels: the topic was Umar, both were posted on Saturday
       evening, and saves and shares were few. Check this guess with more clips.
     - Ways to reach strangers: Instagram **Trial Reels** (shown to non-followers first;
       Metricool can schedule `TRIAL_REEL`), and judging a reel only after 2–3 days.
     - The Uthman reel was posted in its full 1:40 version. On TikTok it got 74 views,
       against 501 for the 44 s Umar clip and 483 for the 71 s Talha clip. On Instagram
       people watched 12 s of 100 s on average. When the owner wants the full version, also
       offer the short cut, posted as a Trial Reel.
   - **Instagram and TikTok are connected (Dec 2026).** The owner linked two claude.ai
     connectors: **Metricool** (Instagram @groupepawan, TikTok @pawan_group; brand timezone
     Asia/Baghdad; YouTube not linked yet) and **Windsor.ai** (Instagram, TikTok Organic).
     The owner said «نە نوکە، دەمێ کلیپەکێ دەم تە پاشی» (not now; when I give you a clip,
     then). So use them only as part of a clip. When the connectors are missing in a
     session, work as before with the owner's screenshots.
   - **Publishing: the owner lets you choose the time (Dec 2026).** «ئەزێ کلیپەکێ دم تە جێکە
     و کا تو جاوا دزانێ کا کەنگی باشە بو بەلاڤ کرنێ وی دەمی بەلاڤکە». So for a new clip
     the owner sends: make it, review it, send the video, cover and caption to the owner,
     then schedule it yourself on Instagram (Reel) and TikTok at the best time and tell the
     owner the day and hour in one line. Don't wait for the owner's OK: «نەنە دێ ئێکە نی
     بوتە هنێرم پاشی جێکە هەر مە بەلاف کرشی» (I'll send a new one; make it and publish it
     too), and on clip 1217: «و پاشی بەلاڤبکە هەمی یاد دەستێ تەدا» (publish it, it is all in your
     hands). Scheduling is not posting now: the owner has the video before it goes out and
     can say stop (then update or remove the scheduled post). Exception: a clip the owner
     says is only for themselves («کلیپێ بەلاڤ نەکە ئەڤە هوسا بومنە», 21 Dec 2026, a nasheed
     montage of the channel's teachers) is sent, never scheduled.
     Still never post a clip the owner did not send for publishing (old clips, short cuts,
     Trial Reels) without asking.
     - **Best time.** Metricool's best-time (Asia/Baghdad) peaks at **10:00 and 18:00**
       every day, highest Wed–Fri; Instagram's own follower activity is Tue/Wed 18:00–21:00;
       the reels that reached strangers (Umar, 5 and 12 Dec) went out on Saturday evening.
       Default: **18:00–19:00 local**, the next day that is not today if the clip is ready
       after 18:00. Re-check `getBestTimeToPostByNetwork` for the coming week each time.
       Pick a minute off the hour (e.g. 18:10).
       **How often matters more than the hour.** In Nov 2026 there were 31 reels (1–2 a day),
       averaging ~1,035 reach each. From 1–17 Dec there were 7, averaging ~513. Followers
       always gave ~100–150; the difference was non-followers. Advise the owner to post one
       clip a day. Before choosing a topic, check that it did not go out in the last month
       (clip 1217, Abu Bakr, repeated the 28 Nov reel «ابو بكر د قورئانێ دا» and reached only
       37 non-followers).
       **Topic mix matters too** (checked 20 Dec 2026). In late Nov, 9 reels averaged ~1,700
       reach. The ones that spread were everyday-life topics that people send to their family:
       «زكرئ پاراستنئ» (4,664 reach, 120 shares, 73 saves), «مه ترسیا غەیبەتێ» (178 shares) and
       «یاریا ب برایێ خو یێ موسلمان نەکە» (2,594). Dec was all companion stories and averaged
       ~500; only the two Umar reels passed 1,200, and most got under 12 shares. The drop began
       on 2 Dec, before the montage style, and watch time stayed the same, so the style is not
       the cause. TikTok held at ~500 a clip. Advise roughly half companion stories and half
       everyday topics (dhikr, parents, family, the tongue and backbiting). In the first hour,
       the owner should share the clip to their story and reply to comments.
     - **How** (worked for clip 1217, 17 Dec 2026). Windsor's `create_video_post` publishes
       at once (its API cannot schedule), so use it only when the owner says "now".
       Scheduling goes through Metricool `createScheduledPost`: blogId 8935240,
       `publicationDate.timezone` Asia/Baghdad, providers instagram + tiktok,
       `instagramData` {"type": "REEL", "showReelOnFeed": true}, the caption as `text`, and
       **`tiktokData.title` = the same full caption** (TikTok refuses the post without a
       title), `videoThumbnailUrl` = the cover. `media` needs a **public URL**: the repo
       n-fxy/skill is public, so encode an upload copy (`-crf 20 -maxrate 7M -movflags
       +faststart`, AAC 192k, about 35 MB for 40 s), commit it and `cover.jpg` (never the
       owner's raw clip) to `publish/<clip>/` on the session branch, push, and pass the
       `raw.githubusercontent.com` URLs. Metricool copies both to its own storage when the
       post is created (the reply shows static.metricool.com links), so remove
       `publish/<clip>/` in a commit right after scheduling. After the hour, `getScheduledPosts`
       (same day) still lists the post with each network's `status` PUBLISHED and its
       `publicUrl`: check it and send the owner the two links. Clip 1217 went out on time.
       **"Now" still means about 15 minutes ahead.** On 21 Dec the owner said «نوکە باڤیێ» and
       the post was moved to the current minute: Instagram was fine, but TikTok went out
       with the first frame instead of the cover (the owner asked «کا کەڤەر»). Posts
       scheduled 40+ minutes ahead kept their TikTok cover. So when the owner wants it now,
       set the time 15 minutes ahead and say so.
       Work the time out again right before `createScheduledPost`, never earlier: on 25 Dec
       (Sa'd clip) 20:40 was set at 20:21, but a restart delayed the call to 20:38, so TikTok
       got only 2 minutes and the owner asked «کەڤەری شبیرنەکە».
17. **"Show the teacher" (سەیدا د کلیپێ دا) and "very clean" (گەلەک ساڤی).** When the owner
   asks for the speaker on screen, alternate `footage` scenes of him with icon cards, one
   after the other (footage, icon, footage, icon…), and open the hook on his footage
   (`footage` with `"hook"`: the gold title above him from frame 0).
   - **Archive footage** is the speaker's video on a clean cream photo card pinned to the
     board (no tilt, light warm grade, light sharpening). Set `meta.source_crop` to
     `[x0, y0, x1, y1]` in source pixels so the card never shows black pillars or the
     clip's burned-in captions (draw the box on a frame and check it first). Card 840×1020
     at cy 0.404 (760×920 at cy 0.462 under a hook title); the crop should have the same
     aspect (≈0.82). The crop stays smaller than the card where possible, so the picture
     is downscaled or only slightly upscaled and stays sharp.
   - **Tighten long pauses.** Cut every pause longer than 0.9 s down to 0.55 s, and cut
     a stuttered repeat («و کو… کو»). Cut the source video and audio together
     (`cut.mov`, one ffmpeg trim/concat), remap word times, and run everything on the cut
     clip. Each `footage` scene must stay between two cut points (`src_start` = its time
     on the cut clock, `src_end` = just before the next cut, so the picture holds instead
     of jumping); put the icon cards across the cut points.
   - Salawat (صلى الله عليه وسلم) said after the Prophet's name goes in the subtitles in
     Arabic script with tashkeel, as he says it (with or without تعالى).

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
| `verse` | Qur'an | Amiri Quran in gold over a turning khatam star; `ayah_num` adds ۝; `reveal` = recitation window |
| `quote` / `hadith` | sayings, fatwas, hadith | manuscript leaf + illuminated headpiece (`speaker`), ink-wipe reveal, `source` in red ink; `hook` (+`hook_size`) = cold-open title, card on screen from frame 0 (rule 16); a Qur'an verse in archive style: `"role": "quran"` (Amiri Quran), `"marks": ["﴿", "﴾"]`, `size` ~92 |
| `name` / `person` | scholars, people, places | mihrab arch with hanging lamp; `epithet`, `dates`, `note`, `image` (portrait in a gold ring) |
| `number` | years, counts | counts up (`count_from`, `count:false`), `unit` in a cartouche, `caption` |
| `points` | lists, comparisons, sources | up to 5 cartouches; per item `at`, `mark:"check"`, `strike_at` |
| `text` / `heading` | key phrase | big text (Noto Sans Arabic), `caption`, `size` |
| `footage` | the user's own video | archive style: pinned photo card (`src_crop`/`meta.source_crop`, `src_start`, `src_end`, `hook` (a `\n` breaks a long question into two lines; keep it clear of the logo, size ~64), `hook_size`, `name`/`name_at`/`name_size` (speaker tag), `w`, `h`, `cy`, `grade` 0.35, `sharpen` 0.35); classic: `frame:"arch"` or `"full"`; synced to the timeline (`src_start`, `speed`) |
| `image` | a still the user gave | arch window, Ken Burns, warm grade |
| `outro` | closing | account name, `@handle`, optional `logo`, `tagline`; `social` rows (instagram / tiktok / youtube + handle) replace the plain handle; `end` to lengthen; fades to lapis |
| `icon` | a thing the speaker names | gold-rimmed medallion with `icon` + `label`; `strike_at` draws a red slash; `label_size`; archive: `card_at` (card drops on that word), `label_at`, `label2`/`label2_at`, `heading`/`heading_at`, `heading2`/`heading2_at` |
| `pair` | two or three things said together | two or three cards (first on the right); `items` [{icon, label, strike_at}], `item_at` absolute times; optional `heading` |
| `story` | a story moment the speaker tells (archive style) | an animated picture on the pinned photo card, **no people**: `story` = `caravan` (camels walking at sunset: the hijra, a journey, trade; `camels` 1–4), `cave` (night, the cave mouth, a spider web spins across it from `web_at`, a dove flies in and sits on its nest from `dove_at`: the cave of Thawr), `kaaba` (3D Kaaba that turns slowly in the Haram at night with circling birds; `angle`, `turn` deg/s), `coins` (a leather purse tips at `pour_at` and gold coins pour onto a cloth and heap up: giving one's wealth, charity; `count`), `archery` (arrows fly in and hit a straw target, a quiver and bow in the sand: an archer, تیرهاڤێژ; `arrow_at` list), `idols` (faceless standing stones on a platform by torch light; add `strike_at` for a red X: never worshipped idols), `days` (timelapse over Makkah's hills and old houses: the sun rises and sets `days` times between `from` and `to`, star marks fill right to left; `three_at` lights three lamps on the hill: «سبعة أيام… ثلاثة نفر»), `third` (a gold medallion splits in three and one third fills at `fill_at`; `days_from`/`days_to` light seven stars above: «ثلث الإسلام»), `earth` (the earth at night turning; lights spread from Makkah at `fill_at`: billions of Muslims today; at `three_at` all go out but three; `full` starts lit), `lanterns` (three brass lanterns under an arcade light one by one at `lamp_at` with `names` tags: the first three Muslims; use lanterns, never figures, for people). Optional `label` + `label_at` (absolute) hanging tag, `label2` + `label2_at` replaces it later, `strike_at` red X, and `heading`. Use it on the word that tells the moment, 3–10 s |
| `lamp` / `lamps` / `khatam` / `crescent` / `arcade` / `mandala` / `girih` / `medallion` | bridges without a concrete noun | ornamental; optional gold `text` caption (`text_role`, `size`, `text_y`, `text_at` relative to the scene start); `crescent` takes `mosque_y` (0.64 with subtitles); `medallion` takes `logo` |

Icons (`house.ICONS`): tasbih, heart, quran, sun, moon, shield, bolt, storm, lantern,
mountain, drone, cannon, flag (battle standard), swords, helmet (warrior), armor (breastplate),
scale (balance: equal/alike, can move), prayer_rug, crown (an empire/state), worshipper (sujood:
worship), worshippers (a row praying: people worshipping), medal (a great virtue), mosque (Islam,
becoming Muslim), door_closed (hiding, fear), door_open (openness), arm (strength), kisra (Persian
state: Taq Kasra arch), rome (Roman state: temple front), spear (رمح), arrows (تیر),
shield_arrows (taking the blows himself: خوە دا بەر), thorn (ستری), red_line (خەتا سۆر),
purse (generosity: مەرد / الجود), kaaba (کەعبە), camel (the hijra: هجرەت), cushion (reclining: پالڤەدای), cloak (putting one's clothes in order: خوە تەرتیب کر), cave (the cave, غار: a rocky hill with a dark mouth; never draw anyone inside), teeth (two teeth falling out, ددان: the familiar tooth sign, no mouth, no blood), chain_broken (a chain of narration, سەنەد, broken: a weak or مونقەتیع report), books (scholars' books with an inkwell), virtues (an unrolled scroll whose lines each open with a gold star: «فەدائیلێت وی گەلەکن», many merits; use it, not `medal`, for a companion's virtues). In a `pair`, each item may
have its own `strike_at`. `hadith`/`quote` and `verse` accept `lines` (explicit line
breaks; `text` must equal the lines joined by spaces). `"watermark": false` hides the
logo on one scene.

Common fields: `bg` (`paper` · `lapis` · `night`), `transition` (`arch` · `star`
· `page` · `light` · `dissolve` · `dark`, default per type), `tdur` (0.6),
`zoom` (slow push-in, 0.035), `subs` (show subtitles), `overlays` (`seal`: red
stamp with `text`; `label`: cartouche with `text`; both take `at`, `x`, `y` as
fractions of the frame).

**Animated story scenes (owner, 25 Dec 2026).** The owner asked whether to change the look to animated people acting out what is said, or 3D. We agreed on no people (the Prophet ﷺ and the companions are never shown, and many scholars disallow drawn faces); instead the owner approved animated story pictures "like camels and many others" («تشتێ وەسا جێکە وەک حشترا و گەلەک دی»). Use `story` scenes for what the speaker talks about (rule 1); keep `icon`/`pair` for quick lists. New stories go in `scripts/mishkat/story.py` (`STORIES`): a class with `__init__(w, h, u, seed, spec)` and `frame(t)` returning an RGB picture of the card size. Rules for new ones: no people or faces, no fake Arabic text (the kiswa band is a gold vine scroll), slow calm motion, the channel palette. Check each new one with stills before using it.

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

## Style (fixed, and deliberately different from the reference videos)

| element | Mishkat style |
|---|---|
| paper | ivory zar-afshan manuscript paper: laid lines, fibres, foxing, **gold flecks**, jadwal frame (gold band + lapis + red rules, corner rosettes) |
| dark backgrounds | lapis lazuli with gold 8-fold girih lattice; night sky with stars and lamp glow; floating gold motes |
| palette | lapis `#162852`, gold `#CAA24C`/`#EED082`, turquoise `#288484`, ink `#261A10`, red ink `#A0241C`, ivory `#F8EFD8` |
| fonts | **One font for all text: Noto Sans Arabic** (Bold; Medium for lighter roles): subtitles, icon tags, headings, hook titles, name card, quotes, numbers, outro, cover. The owner chose it as plain and clear, then asked for the tags "like the one at the bottom" and then "هەمی" (all of it). The only exception is Qur'an verses, which keep Amiri Quran for the Mushaf marks. No Reem Kufi, Aref Ruqaa or Amiri on screen. |
| subtitles | Noto Sans Arabic Bold on a rounded plate (translucent lapis with a double gold frame and end stars; ivory on paper), y ≈ 77 % H, max 2 lines; each word fades/rises in **when spoken** (no dimmed preview); keywords coloured + underline |
| icons | gold-rimmed cream medallions with flat illustrations, label below (subtitle font), appearing on the spoken word |
| branding | logo in a gold ring at the top right of every scene; outro with logo medallion, account name, social rows |
| ornaments | shamsa sunburst, khatam star, mihrab arch + mishkat lamp, hexagonal cartouches, star-row ornaments (**no straight divider lines**) |
| transitions | mihrab-arch iris with gold rim, rotating 8-point star iris, RTL page turn, golden light bloom, dissolve |
| motion | frame and background stay still (no push-in); ink-wipe reveals right-to-left, gentle lamp swing, counting numbers, icons pop in on their word |
| sound | narration only + soft synthesized whoosh (pans right→left), paper rustle, low stamp thud, air swell; **no music**; loudness −14 LUFS; effects kept low (−16 dB by default; the owner asked twice, then «بو هەرجار بلا هەسا بت», and on clip 1217 a third time at −10: keep −16 or lower for every clip) |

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
