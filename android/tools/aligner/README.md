# Ayah timings for reciters mp3quran has none for

The player follows the ayahs, and the audio tafsir pauses the reciter between them, with each surah's ayah start
times. mp3quran.net gives them for most reciters; for the others (Maher al-Muaiqly's murattal, Peshawa Qadir
Kurdi, Muhammad al-Luhaidan, Badr al-Turki, Muhammad al-Muhaisni) they are found here, from the recordings.

1. **align.py**: the surah's text, romanised, is aligned with the recording by torchaudio's MMS forced aligner
   (MMS_FA: a wav2vec2 model trained on speech in 1100 languages). A star token before every word takes in what is
   not in the text (the isti'adha or basmala when it is not said, a pause, an ayah said twice). Each ayah's start is
   its first word's first letter. A long surah is aligned three minutes of text at a time.

       pip install torch torchaudio uroman
       python3 align.py AUDIO_DIR OUT_DIR $(seq 1 114)      # AUDIO_DIR/001.mp3 ... -> OUT_DIR/001.json ...

   About 8 times faster than real time on four cores (BF16=1: twice that).
2. **post.py**: moves each start back into the pause before it (at most 0.25 s, as mp3quran's are), so the tafsir
   pauses the reciter between two ayahs, and leaves out a surah whose ayahs are not all there in order, or whose
   ayahs are often far longer or shorter, in their share of the surah, than with the reciters mp3quran has timings
   for. It also notes the surahs whose recording starts with the isti'adha.

       python3 post.py AUDIO_DIR OUT_DIR ID                 # -> ../timings/ID.json

3. `python3 android/tools/build_reciters.py` puts them in `www/data/rec/ID.json`.

Checked against mp3quran's own timings for Khalid al-Jalil and Idrees Abkar (surahs 50 to 70, 1500 ayahs):
see the numbers in the commit that added this.
