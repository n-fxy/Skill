#!/usr/bin/env python3
"""Check unclear words: score candidate transcripts of audio spans with the Badini CTC model.

  python3 score.py work/voice.wav tests.json [--model computeram/badini-w2v-bert-normalized]

tests.json: [{"s": 19.0, "e": 20.3, "cands": ["تو ژ درونا دترسی", "تو ژ جنا دترسی"]}, ...]
Prints the model's own reading of each span and the candidates, most likely first
(lower = closer to the audio). Use it when the transcript is unclear or when you
normalise a word, so the subtitle keeps what the speaker actually says. A big gap
(> ~5) is a clear answer; a small one is not: then ask the user.
Loads only weights/config (safetensors); nothing from the model repo is executed."""
import argparse
import json
import subprocess

import numpy as np
import torch
import torch.nn.functional as F
from transformers import Wav2Vec2BertForCTC, Wav2Vec2BertProcessor

ap = argparse.ArgumentParser()
ap.add_argument("audio")
ap.add_argument("tests")
ap.add_argument("--model", default="computeram/badini-w2v-bert-normalized")
a = ap.parse_args()
model_dir, wav, tests = a.model, a.audio, json.load(open(a.tests, encoding="utf-8"))
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
audio = np.frombuffer(raw, np.float32).copy()
proc = Wav2Vec2BertProcessor.from_pretrained(model_dir)
model = Wav2Vec2BertForCTC.from_pretrained(model_dir).eval()
blank = proc.tokenizer.pad_token_id
for t in tests:
    seg = audio[int(t["s"] * 16000): int(t["e"] * 16000)]
    with torch.no_grad():
        logits = model(**proc(seg, sampling_rate=16000, return_tensors="pt")).logits
    lp = F.log_softmax(logits, -1).transpose(0, 1)
    print(f"=== {t['s']}-{t['e']}  greedy: {proc.tokenizer.batch_decode(torch.argmax(logits, -1))[0]}")
    res = []
    for c in t["cands"]:
        tgt = proc.tokenizer(c).input_ids
        loss = F.ctc_loss(lp, torch.tensor([tgt]), torch.tensor([lp.shape[0]]), torch.tensor([len(tgt)]),
                          blank=blank, reduction="sum", zero_infinity=True)
        res.append((float(loss), c))
    for l_, c in sorted(res):
        print(f"   {l_:8.2f}  {c}")
