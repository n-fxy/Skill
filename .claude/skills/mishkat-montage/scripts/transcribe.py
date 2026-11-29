#!/usr/bin/env python3
"""Optional speech-to-text with word timestamps (Arabic, English, ...).

  python3 transcribe.py work/voice.wav -o work/words.json [--lang ar] [--model small]

Tries faster-whisper, then openai-whisper. Both need to download model weights
(huggingface.co / openaipublic.azureedge.net); if the network blocks that, or
the language is unsupported (Whisper has no Kurdish), this exits with code 2
and you should ask the user for the narration text and use align.py instead.
"""
import argparse
import json
import sys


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
    words = None
    try:
        from faster_whisper import WhisperModel
        m = WhisperModel(a.model, device="cpu", compute_type="int8")
        segs, _ = m.transcribe(a.audio, language=a.lang, word_timestamps=True, vad_filter=True)
        words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
    except Exception as e:  # noqa: BLE001
        print(f"faster-whisper unavailable: {e}", file=sys.stderr)
    if words is None:
        try:
            import whisper
            m = whisper.load_model(a.model)
            r = m.transcribe(a.audio, language=a.lang, word_timestamps=True)
            words = [{"w": w["word"].strip(), "s": round(w["start"], 3), "e": round(w["end"], 3)}
                     for s in r["segments"] for w in s.get("words", [])]
        except Exception as e:  # noqa: BLE001
            print(f"openai-whisper unavailable: {e}", file=sys.stderr)
    if not words:
        print("No speech recogniser available -> ask the user for the script and use align.py", file=sys.stderr)
        sys.exit(2)
    words = [w for w in words if w["w"]]
    json.dump(words, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(" ".join(w["w"] for w in words))
    print(f"\n{len(words)} words -> {a.out}")


if __name__ == "__main__":
    main()
