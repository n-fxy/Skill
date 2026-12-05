#!/usr/bin/env python3
"""AI voice-over in Sorani (Central Kurdish) + exact word timings, offline.

  python3 tts_ckb.py --text script.txt -o work/      # -> work/voice.wav, work/words.json, work/phrases.json
  options: --speed 1.12 (faster than the read-Bible default) · --pause 0.35 (s between lines)

Model: multilingual-tts/VITS-OpenBible-Central-Kurdish (VITS, Coqui TTS, CC BY-SA 4.0 —
credit it in the post: "AI voice: VITS Open Bible Central Kurdish, CC BY-SA 4.0").
Setup once:  pip install torch torchaudio torchcodec --index-url https://download.pytorch.org/whl/cpu
             pip install coqui-tts
The checkpoint is opened with torch.load(weights_only=True) (tensors only, no pickled code)
and the model is built from its JSON config.

Script format: one phrase per line (a line = one subtitle phrase and one short pause),
"|" also splits, "*word*" marks a keyword, "#" lines are comments. The model reads only
Sorani letters: digits are spelled out (30 -> سی), Latin words are dropped, so write
names in Kurdish letters. Word times come from the model's own durations, so subtitles
and caption pops match the voice exactly.
"""
import argparse
import json
import os
import re
import wave

import numpy as np

REPO = "multilingual-tts/VITS-OpenBible-Central-Kurdish"

UNITS = ["سفر", "یەک", "دوو", "سێ", "چوار", "پێنج", "شەش", "حەوت", "هەشت", "نۆ"]
TEENS = ["دە", "یازدە", "دوازدە", "سێزدە", "چواردە", "پازدە", "شازدە", "حەڤدە", "هەژدە", "نۆزدە"]
TENS = ["", "", "بیست", "سی", "چل", "پەنجا", "شەست", "حەفتا", "هەشتا", "نەوەد"]
EAST = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def say_number(n):
    n = int(n)
    if n < 10:
        return UNITS[n]
    if n < 20:
        return TEENS[n - 10]
    if n < 100:
        t, u = divmod(n, 10)
        return TENS[t] + ("" if u == 0 else " و " + UNITS[u])
    if n < 1000:
        h, r = divmod(n, 100)
        head = "سەد" if h == 1 else UNITS[h] + " سەد"
        return head + ("" if r == 0 else " و " + say_number(r))
    for size, word in ((10 ** 9, "ملیار"), (10 ** 6, "ملیۆن"), (1000, "هەزار")):
        if n >= size:
            q, r = divmod(n, size)
            head = word if (q == 1 and size == 1000) else say_number(q) + " " + word
            return head + ("" if r == 0 else " و " + say_number(r))
    return str(n)


def spoken(text):
    text = text.translate(EAST)
    text = re.sub(r"(\d)[,٬](\d{3})", r"\1\2", text)
    text = re.sub(r"\d+", lambda m: say_number(m.group()), text)
    return text.replace("،", ",").replace("؛", ";").replace("؟", "?").replace("…", "...")


def load_model():
    import torch
    from huggingface_hub import hf_hub_download
    from TTS.tts.configs.vits_config import VitsConfig
    from TTS.tts.models.vits import Vits
    cfg_path = hf_hub_download(REPO, "config.json")
    ckpt = hf_hub_download(REPO, "model_last.pth")
    cfg = VitsConfig()
    cfg.load_json(cfg_path)
    model = Vits(cfg)
    model.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True)["model"])
    model.eval()
    return model, cfg


def synth_line(model, cfg, text, speed):
    import torch
    ids = model.tokenizer.text_to_ids(text)
    model.length_scale = 1.0 / speed
    with torch.no_grad():
        out = model.inference(torch.LongTensor(ids)[None])
    wav = out["model_outputs"][0, 0].numpy().astype(np.float32)
    dur = out["durations"][0, 0].numpy().astype(np.float32)          # frames per token
    hop = cfg.audio.hop_length / cfg.audio.sample_rate
    id2c = model.tokenizer.characters.id_to_char
    blank = model.tokenizer.characters.blank
    t = 0.0
    words, cur, cur_s = [], "", None
    for i, d in zip(ids, dur):
        ch = id2c(i)
        if ch != blank:
            if ch == " ":
                if cur.strip():
                    words.append([cur, cur_s, t])
                cur, cur_s = "", None
            else:
                if cur_s is None:
                    cur_s = t
                cur += ch
        t += float(d) * hop
    if cur.strip():
        words.append([cur, cur_s, t])
    return wav, words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--speed", type=float, default=1.12)
    ap.add_argument("--pause", type=float, default=0.35)
    ap.add_argument("--lead", type=float, default=0.25, help="silence before the first line")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    lines = []
    for raw in open(a.text, encoding="utf-8"):
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        lines += [p.strip() for p in raw.split("|") if p.strip()]
    model, cfg = load_model()
    sr = cfg.audio.sample_rate
    model.length_scale = 1.0 / a.speed
    audio = [np.zeros(int(sr * a.lead), np.float32)]
    t0 = a.lead
    words, phrases = [], []
    for line in lines:
        keys = {re.sub(r"[^\w]", "", w) for w in re.findall(r"\*([^*]+)\*", line)}
        text = spoken(line.replace("*", ""))
        wav, ws = synth_line(model, cfg, text, a.speed)
        for j, (w, s, e) in enumerate(ws):
            core = re.sub(r"[^\w]", "", w)
            words.append({"w": w, "s": round(t0 + s, 3), "e": round(t0 + e, 3),
                          "k": 1 if core in keys else 0, **({"br": True} if j == 0 else {})})
        dur = len(wav) / sr
        phrases.append({"text": line.replace("*", ""), "s": round(t0, 3), "e": round(t0 + dur, 3)})
        audio += [wav, np.zeros(int(sr * a.pause), np.float32)]
        t0 += dur + a.pause
    x = np.concatenate(audio)
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    with wave.open(os.path.join(a.out, "voice.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    json.dump(words, open(os.path.join(a.out, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(phrases, open(os.path.join(a.out, "phrases.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(lines)} lines, {len(words)} words, {t0:.2f} s -> {a.out}/voice.wav, words.json, phrases.json")
    for p in phrases:
        print(f"  {p['s']:6.2f}-{p['e']:6.2f}  {p['text']}")


if __name__ == "__main__":
    main()
