# The audio tafsir: cutting Mamosta Tahsin's lessons

Mamosta Tahsin Ibrahim Doski's recorded tafsir lessons (one per surah; al-Baqarah in four parts) play
Muhammad Siddiq al-Minshawi's murattal one ayah, or a few, at a time and then explain them. These scripts find
Minshawi's recitation in each lesson and keep what lies between, one clip per ayah (or group of ayahs), so the app
can play the explanation after any reciter's ayah.

Work in a folder of your own (nothing here is committed), with:

- `lessons/NNN.opus` — the lessons (`002a` … `002d` for al-Baqarah's parts, `001.mp3` for al-Fatiha);
- `minshawi/NNN.mp3` — Minshawi's murattal from `https://cdn.mp3quran.net/audio/muhammad-minshawi/r1/NNN.mp3`,
  the recording the lessons use (his ayah timings, `data/rec/minshawi.json`, come with it).

Then, for each surah N (Python 3 with numpy, and ffmpeg):

```
python3 tafcut.py N lessons/NNN*.opus > plans/N.json   # where Minshawi is heard in the lesson
python3 attrib.py N > groups/N.json                    # which ayahs each explanation follows
python3 cut.py N                                       # out/tafsir/NNN/<key>.m4a, out/info/N.json
python3 check.py N                                     # checks/N.json
python3 fix.py N        # only if checks/N.json found recitation left in a clip; then cut.py and check.py again
python3 manifest.py                                    # data/tafsir.json, and the clips into place
```

- **tafcut.py** compares 10 ms log-mel frames. A coarse search every 10 s of Minshawi gives sure points (a chain
  that only moves forward), then each stretch of Minshawi is searched between them and followed frame by frame
  until the lesson stops sounding like it (his own recording matches at 0.6-0.9, other speech below 0.4).
- **attrib.py** joins stretches heard back to back, then matches each stop in the lesson to the end of an ayah in
  Minshawi's timings (or to a pause inside a long ayah, which Mamosta Tahsin sometimes explains in parts) with a
  dynamic programme. The key of a clip is the last ayah before it (`b` = after the basmala, `0` = before the
  first recitation).
- **cut.py** starts each piece after Minshawi's last sound has died away, ends it before he starts again, evens the
  level per lesson (−18 dBFS speech, near the reciters') and encodes AAC 32 kb/s mono.
  Where Minshawi read only the basmala and the first ayah was not played (al-Baqarah), his own basmala is split
  off the first explanation.
- **check.py** compares how long he speaks for each ayah with the length of the book's text for it (Tafsira
  Sanahi, `t4` in `data/q/N.json`; he reads it and explains around it, at about 13 letters a second), and looks
  for Minshawi's voice left inside a clip (2 s pieces of each clip against Minshawi around its ayahs).
- **fix.py** follows such a piece of Minshawi frame by frame (the search had missed it, usually the first words of
  an ayah) and takes it out of the clip.

For the whole Quran: 6338 clips, 33 hours, 491 MB; 5033 checked units, a median of 13.5 letters a second (80% of
them between 11.8 and 14.9), three where he speaks well beyond the book's text, none with recitation left.

Al-Fatiha was cut by ear (its `groups/1.json` holds the spans, `"exact": true`).

By hand since: al-Baqarah's first explanation (`1`) now starts at 16.45 s of the lesson, after Minshawi's
alif-lam-mim (10.2-15.6 s; another take than his murattal file, so tafcut.py had not found it); `"manual"` in
`groups/2.json`. A surah cut again gets a higher `REV` in manifest.py (`"v"` in data/tafsir.json): the app then
throws away the clips of it saved before (DownloadService.dropOldTafsir, and downloads.js on the web).
