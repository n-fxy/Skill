# Montage skills

Claude Code skills for vertical video editing (Reels / TikTok / Shorts). Each skill
lives in `.claude/skills/<name>/` and Claude Code loads it automatically in any
session that has this repository selected.

| skill | style |
|---|---|
| `mishkat-montage` — مِشكاة | Islamic style: manuscript paper, lapis and night skies, girih lattices, gold Qur'an verses, Naskh subtitles. No music. |
| `royale-montage` — کلاش ڕۆیاڵ | Clash Royale gaming style: gold/white game lettering that pops in word by word, reward icons, falling coins and cards, info cards, word pills, game sound effects. Kurdish, Arabic, English. |

## Mishkat Montage — مِشكاة

Send a narrated clip plus the account name (and the narration text for Kurdish), and say:

> منتج عليه

Style: zar-afshan manuscript paper, lapis lazuli and night-sky backgrounds,
girih star lattices, shamsa medallions, mihrab-arch name cards with a hanging
lamp, gold Qur'an verses, illuminated quote cards, word-by-word Naskh subtitles,
Islamic-geometry transitions. No music.

## Royale Montage — کلاش ڕۆیاڵ

Send the voice-over (audio or video), the Kurdish script, the account name and
@handle — optionally your own gameplay clips, screenshots, a logo and a music
file — and say:

> کلیپەکێ کلاش ڕۆیالێ ژ ڤێ چێکە

Everything visual is drawn by code (no game assets): gold treasury / royal-blue /
purple / sunburst backgrounds, chests, coins, crowns, trophies, gems and gifts,
reward cards with headers, counting numbers and coin bursts. See
`.claude/skills/royale-montage/SKILL.md` and `examples/giveaway_ku.json`.

## Use them in every session (without selecting this repo)

Upload a skill folder (e.g. `.claude/skills/royale-montage`) as a zip in
claude.ai → Settings → Skills.

Fonts (Amiri, Amiri Quran, Aref Ruqaa, Noto Naskh Arabic, Reem Kufi, Noto Kufi
Arabic, Lilita One) are under the SIL Open Font License.
