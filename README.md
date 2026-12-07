# Mishkat Montage — مِشكاة

Claude Code skill for Islamic-style vertical video editing (Reels / TikTok / Shorts).

The skill lives in `.claude/skills/mishkat-montage/`. Claude Code loads it
automatically in any session that has this repository selected.

## Usage

Start a Claude Code session with this repository, send a narrated clip plus the
account name, and say:

> منتج عليه

Style: zar-afshan manuscript paper, lapis lazuli and night-sky backgrounds,
girih star lattices, shamsa medallions, mihrab-arch name cards with a hanging
lamp, gold Qur'an verses, illuminated quote cards, word-by-word Naskh subtitles,
Islamic-geometry transitions. No music.

Kurdish Badini narration is transcribed automatically when the environment's
network allows `huggingface.co` and `us.aws.cdn.hf.co` (first run downloads a
2.4 GB model); otherwise, or for Sorani, send the narration text too.

## Use it in every session (without selecting this repo)

Upload `.claude/skills/mishkat-montage` as a zip in claude.ai → Settings → Skills.

Fonts (Amiri, Amiri Quran, Aref Ruqaa, Noto Naskh Arabic, Reem Kufi) are under
the SIL Open Font License.
