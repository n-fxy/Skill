#!/usr/bin/env python3
"""Optional speech-to-text with word timestamps (Arabic, English, Kurdish Badini, ...).

  python3 transcribe.py work/voice.wav -o work/words.json [--lang ar] [--model small]
  python3 transcribe.py work/voice.wav -o work/words.json --lang badini

Arabic/English/...: tries faster-whisper, then openai-whisper.
Kurdish Badini (--lang badini | kmr | ku): a wav2vec2-BERT CTC model fine-tuned on
Badini in Arabic script (default computeram/badini-w2v-bert-normalized, ~2.4 GB;
needs `pip install torch transformers` and network access to huggingface.co and
us.aws.cdn.hf.co). Only weights/config are loaded; no code from the model repo runs.
Sorani is not covered.

All models need to download weights; if the network blocks that, or the language
is unsupported, this exits with code 2 and you should ask the user for the
narration text and use align.py instead. Always review the transcript: Arabic
quotations (Qur'an, hadith, dhikr) come out phonetically in Kurdish letters and
must be rewritten in Arabic script; unclear words should be confirmed by the user.
"""
import argparse
import json
import subprocess
import sys

BADINI = ("ku", "kmr", "badini")
SORANI = ("ckb", "sorani")


def transcribe_badini(audio, model_id):
    """CTC greedy decode with word offsets, in ~20 s chunks cut at quiet points."""
    import numpy as np
    import torch
    from transformers import Wav2Vec2BertForCTC, Wav2Vec2BertProcessor

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    speech = np.frombuffer(raw, np.float32).copy()
    sr = 16000
    dur = len(speech) / sr
    proc = Wav2Vec2BertProcessor.from_pretrained(model_id)
    model = Wav2Vec2BertForCTC.from_pretrained(model_id).eval()

    def quiet_cut(t_target, win=2.0):
        s0, s1 = max(0, int((t_target - win) * sr)), min(len(speech), int((t_target + win) * sr))
        seg = speech[s0:s1]
        k = len(seg) // 160
        e = (seg[: k * 160].reshape(k, 160) ** 2).mean(1)
        return (s0 + int(np.argmin(e)) * 160) / sr

    cuts = [0.0]
    while dur - cuts[-1] > 24:
        cuts.append(quiet_cut(cuts[-1] + 20))
    cuts.append(dur)
    words = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        seg = speech[int(a * sr): int(b * sr)]
        with torch.no_grad():
            logits = model(**proc(seg, sampling_rate=sr, return_tensors="pt")).logits
        tpf = (len(seg) / sr) / logits.shape[1]
        dec = proc.tokenizer.batch_decode(torch.argmax(logits, -1), output_word_offsets=True)
        for w in dec.word_offsets[0]:
            words.append({"w": w["word"], "s": round(a + w["start_offset"] * tpf, 3),
                          "e": round(a + w["end_offset"] * tpf, 3)})
    # the model emits punctuation as separate tokens: attach it to the previous word
    punct = "،,.؟?:!؛"
    out = []
    for w in words:
        lead = len(w["w"]) - len(w["w"].lstrip(punct))
        if out and lead:
            out[-1]["w"] += w["w"][:lead]
            w = dict(w, w=w["w"][lead:])
        if not w["w"]:
            continue
        out.append(w)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--lang", default=None)
    ap.add_argument("--model", default="small")
    ap.add_argument("--badini-model", default="computeram/badini-w2v-bert-normalized")
    a = ap.parse_args()
    if a.lang in SORANI:
        print("No Sorani recogniser here -> ask the user for the script, then use align.py", file=sys.stderr)
        sys.exit(2)
    words = None
    if a.lang in BADINI:
        try:
            words = transcribe_badini(a.audio, a.badini_model)
        except Exception as e:  # noqa: BLE001
            print(f"Badini model unavailable: {e}\n(pip install torch transformers; the network must allow "
                  "huggingface.co and us.aws.cdn.hf.co) -> or ask the user for the script and use align.py",
                  file=sys.stderr)
            sys.exit(2)
    if words is None:
        try:
            from faster_whisper import WhisperModel
            m = WhisperModel(a.model, device="cpu", compute_type="int8")
            segs, _ = m.transcribe(a.audio, language=a.lang, word_timestamps=True, vad_filter=True)
            words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)}
                     for s in segs for w in s.words]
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
