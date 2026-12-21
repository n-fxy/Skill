# Ayah starts found in the recordings

The player follows the ayahs, and the audio tafsir pauses the reciter between them, with each surah's ayah start
times (`www/data/rec/<id>.json`). mp3quran.net gives them for most reciters, but they are often a little early (in
the long vowel that ends the ayah before, so the tafsir cut the reciter off), and for some surahs they were made for
another edit of the recording (Raad Kurdi's ar-Rahman: every start 47 s late). For some reciters it has none.
The tools here find them in the recordings themselves, with torchaudio's MMS forced aligner (MMS_FA: a wav2vec2
model trained on speech in 1100 languages) and the pauses of the recording.

    pip install torch torchaudio uroman      # and ffmpeg

- **refine.py ID** (reciters mp3quran has timings for): fetches each surah file, and
  1. finds the shift that puts the most starts in a pause of the recording; when it is more than 1.5 s and clearly
     better than none, every start moves by it;
  2. moves a start that lies well inside a pause to just before the pause's end (half the pause, at most 0.25 s,
     before the sound); any other start is looked for again, by aligning the last words of the ayah before and the
     first words of its own ayah with 3 s of the recording either side, and goes just before its first word;
  3. when the starts still do not fit the recording, aligns the whole surah as below; a surah that does not pass
     post.py's check then is left without timings.
- **align.py AUDIO_DIR OUT_DIR SURAH...** (reciters mp3quran has none for): aligns the surah's whole text,
  romanised, with the recording. A star token before every word takes in what is not in the text (an isti'adha or
  basmala not said, a pause, an ayah said twice); a long surah goes three minutes of text at a time. About 8 times
  faster than real time on four cores (BF16=1: twice that, a little less sure; QINT8=1, the model's linear layers
  in 8-bit integers: 1.7 times as fast, and 98% of the starts within 0.1 s of the full model's). A run that is
  stopped goes on where it was: the model's output so far is kept in `OUT_DIR/NNN.json.em`, and `STOP_AT=t`
  (seconds since 1970) stops a run at that time, so that it fits a time limit. Then
  **post.py AUDIO_DIR OUT_DIR ID** moves each start into the pause before it, and leaves out a surah whose ayahs are
  not all there in order, or are often far longer or shorter, in their share of the surah, than with the other
  reciters; it also notes the surahs whose recording starts with the isti'adha.
  Where the same words come again and again (ash-Shu'ara's refrains), a window can take a later repeat for the
  words it holds and run ahead; such a surah (many ayahs with `sc` under 0.3, or out of order) is aligned again
  whole, with `LIMIT=2e9` (2 GB): done for luhaidan's and peshawa's ash-Shu'ara.
  The separate letters some surahs start with are aligned as they are said, a word each ("alif laam miim"), not as
  written (written, the basmala's last words took the letters and ayah 1 started seconds late, so the tafsir cut
  in after "alif"). When no "bismillah" is heard (greedy decoding) before the second ayah, the surah is aligned
  again without the isti'adha and basmala, which would otherwise take ayah 1's first words.
- **first.py ID SURAH...** finds ayah 1's start again from the opening of the recording only (the first 2.5 MB is
  fetched, or `AUDIO=dir` with `NNN.mp3`): for the surahs that start with letters, and for recordings without a
  basmala; it also moves the start after an ayah that is only letters (al-Baqarah's ayah 2), when the aligner is
  sure of it (0.3), and only when the ayahs after them are found within 1.5 s of where the app has them (else the
  opening is not what it seems: Qatami's az-Zalzala is said twice). `DRY=1` only prints. Run for all reciters on
  the 29 surahs with letters and on every surah without a basmala; where the ayahs after ayah 1 were off too (a
  recording without a basmala aligned with it), the whole surah was aligned again (align.py, now with only the
  opening words heard).
  Ayman Suwaid's (al-Mushaf al-Mu'allim, the teaching recitation) and Islam Sobhi's: first.py was checked by ear
  (Whisper on each file's opening, and the pauses), and six of its moves were wrong and put back
  (`tools/timings/`): into the isti'adha or basmala where it heard no "bismillah", into a piece of another ayah a
  file starts with, into the closure of a doubled letter ("sabbaha"). Suwaid says Nun wal-qalam twice (with izhar,
  then idgham): ayah 1 starts at the first.

- **stops.py LEVELS_DIR ID...**: where the audio tafsir may stop the reciter, from the loudness of each recording
  (`LEVELS_DIR/<id>/NNN.npy`, `post.levels` as float16): a clear pause (0.15 s or more, down to the recording's
  silence in his long pauses) at each ayah end, or none (he joins the two ayahs), and then the tafsir waits for his
  next stop (a short dip right at the start breaks up a run of more than two). Writes `../stops/<id>.json` and
  `"c"` in `www/data/rec/<id>.json` (see its docstring). A dip counts from 6 dB below the voice around it (some
  recordings, Maher al-Muaiqly's murattal and Idrees Abkar's among them, are pressed into 10 dB from silence to
  voice, and their pauses are only 8 dB down), and is a stop when it falls near the recording's own silence.
  Run for all 24 reciters: 0 to 8% of ayah ends without a stop (Abdulbasit, Husary, Minshawi: almost none; Ali
  Jaber, Raad Kurdi: 7 to 8%), and at most 5 explanations at one stop.

Both write `../timings/<id>.json` (`{"t": {surah: [start ms of each ayah]}, ...}`); then
`python3 android/tools/build_reciters.py` puts them in `www/data/rec/<id>.json`. Al-Fatiha keeps the starts in
`FIXED` (checked by ear).

Checked against the whole-surah alignment of Raad Kurdi's surahs 50 to 70 (361 ayahs): mp3quran's starts were in
the pause before their ayah for 89.5% of the ayahs and had the ayah before still sounding just before them for
11.9%; refined, 93.9% and 5.8% (most of the rest join two ayahs without a pause). align.py's starts against
mp3quran's for Khalid al-Jalil (surahs 56 to 60): 95% within half a second, 97% within a second.

- **leads.py LEVELS_DIR ID...**: where the reciter's voice has ended before each of those stops (the same levels).
  A stop is near the end of his pause, so with a reciter who pauses long the listener waited through all of it before
  the explanation (al-Husary: about 3 s at each ayah). Where his voice ended at least 0.4 s before the stop (half way
  down from his voice to the pause, plus 0.25 s for the echo), the player pauses him there, and after the clips goes
  on from the stop. Writes `../leads/<id>.json` and `"e"` in `www/data/rec/<id>.json`. Run for all 26 reciters:
  at 85 to 97% of the stops for al-Husary (1.9 s sooner on average), Abdulbasit, Ayyub, Suwaid and Maher's murattal,
  about 65% for Minshawi and Ali Jaber, at most 22% (most under 5%) for the others.
