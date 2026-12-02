#!/usr/bin/env python3
"""Optional speech-to-text with word timestamps (English, Arabic, ...; NOT Kurdish).

  python3 transcribe.py work/voice.wav -o work/words.json [--lang en] [--model small]

Uses faster-whisper (pip install faster-whisper; downloads the model from
huggingface.co). Audio is decoded with ffmpeg and passed as an array, so the
PyAV version does not matter. Exit code 2 = no recogniser or Kurdish -> ask the
user for the script and use align.py.
"""
import argparse
import json
import subprocess
import sys

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--lang", default=None)
    ap.add_argument("--model", default="small")
    a = ap.parse_args()
    if a.lang in ("ku", "ckb", "kmr", "badini", "sorani"):
        print("Whisper does not support Kurdish -> ask the user for the script, then use align.py", file=sys.stderr)
        sys.exit(2)
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("faster-whisper not installed (pip install faster-whisper)", file=sys.stderr)
        sys.exit(2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.audio, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    try:
        m = WhisperModel(a.model, device="cpu", compute_type="int8")
        segs, _ = m.transcribe(audio, language=a.lang, word_timestamps=True)
        words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
    except Exception as e:  # noqa: BLE001
        print(f"recogniser failed: {e}", file=sys.stderr)
        sys.exit(2)
    words = [w for w in words if w["w"]]
    json.dump(words, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(" ".join(w["w"] for w in words))
    print(f"\n{len(words)} words -> {a.out}")


if __name__ == "__main__":
    main()
