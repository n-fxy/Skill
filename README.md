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

## Excel version

`showroom/excel/showroom-template.xlsx` is the same system as an Excel workbook
(right to left, Kurdish Badini), built by `showroom/excel/build_showroom_xlsx.py`:

- **گرێبەست**: one row per contract, same columns as the paper form; day and
  amount owed are calculated.
- **مێژوویا ترومبێلێ**: type a plate or chassis number in the yellow cell to see the
  car's whole history, first and current owner, and price change. Plates typed with
  Kurdish digits or without spaces are recognised; a shared chassis number links
  plate changes and exchanges.
- **کڕیار و فروشیار**: search a name or phone number.
- **پوختە**: totals and the list of money still owed, with overdue dates in red.
- **چاپا گرێبەستێ**: type a contract number and print it as a contract sheet.
- **ڕێکخستن**: showroom name, contract terms and dropdown lists.

Only Excel 2007-era functions are used (Excel 2010+, Excel on phones, LibreOffice,
Google Sheets). The web app's "داگرتن بۆ ئێکسێلی" button exports contracts as CSV in
the same column order, ready to paste from row 2 of the contracts sheet.

    python showroom/excel/build_showroom_xlsx.py out.xlsx [contracts.json] [plate]

### Excel with an entry form (.xlsm)

`showroom/excel/showroom-form-template.xlsm` adds a **فۆرم** sheet in front: a blue
panel with gold-on-blue labels and white boxes, three fields to a row:

- contract number, sale/exchange choice; date, day (from the date) and time side by side;
- seller, buyer and the registered owner (خودانێ سەنەوییێ): name, mobile next to it,
  and where they live;
- car: plate, make, model, engine number and chassis number, each with a
  "درستە / نە درستە" choice (red when not correct), colour;
- money: bought for, sold for, profit (calculated), received, owed, due date;
  fine in dinars with a "واصل / غیر واصل" choice;
- notes 1 and 2 come from the settings sheet and print on every contract; note 3 is
  free text per contract.

Its buttons run VBA macros:

- **زێدەکرن**: checks the form (plate or chassis number required, no duplicate
  contract number) and saves it as a new row on the contracts sheet.
- **بینە ب ژمارێ** / **نووکرن**: load a saved contract by its number, then save changes.
- **پاقژکرن**: empties the form and fills in the next contract number, date and time.
- **چاپکرن** / **مێژوویا ترومبێلێ**: open the printable contract or the car's history.

The summary sheet totals purchases, sales and profit and lists fines not marked
واصل, with the seller's name and mobile.

Built by `showroom/excel/build_showroom_xlsm.py`. That script writes the VBA project
itself (`vba_project.py`, following MS-OVBA and MS-CFB): source only, so Excel compiles
it on open. The VBA is ASCII; the Kurdish messages it shows are in hidden column N of
the form sheet. Excel blocks macros in downloaded files: right-click the file →
Properties → Unblock, then Enable Content.

    python showroom/excel/build_showroom_xlsm.py out.xlsm [contracts.json|-] [instagram]
