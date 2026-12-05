# Mishkat Montage — مِشكاة

Claude Code skill for Islamic-style vertical video editing (Reels / TikTok / Shorts).

The skill lives in `.claude/skills/mishkat-montage/`. Claude Code loads it
automatically in any session that has this repository selected.

## Usage

Start a Claude Code session with this repository, send a narrated clip plus the
account name (and the narration text for Kurdish), and say:

> منتج عليه

Style: zar-afshan manuscript paper, lapis lazuli and night-sky backgrounds,
girih star lattices, shamsa medallions, mihrab-arch name cards with a hanging
lamp, gold Qur'an verses, illuminated quote cards, word-by-word Naskh subtitles,
Islamic-geometry transitions. No music.

## Use it in every session (without selecting this repo)

Upload `.claude/skills/mishkat-montage` as a zip in claude.ai → Settings → Skills.

Fonts (Amiri, Amiri Quran, Aref Ruqaa, Noto Naskh Arabic, Reem Kufi) are under
the SIL Open Font License.

---

# سیستەمێ مەعرەزێ — Car showroom system

`showroom/index.html` is a single-file web app (Kurdish Badini, right to left) for
a car showroom that buys, sells and exchanges cars.

- Record every contract with all the fields of the paper form: both parties,
  plate, make, body, model year, chassis and engine numbers, colour, registered
  owner, registration number, price, amount received, amount still owed, fees
  and notes.
- Type a plate number in the plate-shaped search box and press Enter to open
  that car's full history in one click: its chain of owners, every contract,
  and how its price changed. Contracts that share a plate or a chassis number
  are joined into one history, so a car keeps its history after a plate change.
- Pages for customers, contracts and money still owed; a printable contract sheet.

Open the file in any browser: it saves to that browser (localStorage). Back it
up with Settings → JSON export. Published as a Claude artifact, it saves to the
artifact database and can read a photo of a paper contract to fill the form.
