#!/usr/bin/env python3
"""Transcribe a video/audio locally with faster-whisper (free, nothing uploaded).
Usage: python3 transcribe.py INPUT OUT_PREFIX [--model small] [--lang en]
Writes OUT_PREFIX.srt (source language, short cues for reels) and OUT_PREFIX.words.json."""
import argparse, json
from faster_whisper import WhisperModel

def ts(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

ap = argparse.ArgumentParser()
ap.add_argument("input"); ap.add_argument("out")
ap.add_argument("--model", default="small"); ap.add_argument("--lang", default=None)
ap.add_argument("--max-words", type=int, default=7, help="max words per cue (reels: short cues)")
a = ap.parse_args()

model = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, info = model.transcribe(a.input, language=a.lang, word_timestamps=True, vad_filter=True)
words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for seg in segs for w in (seg.words or [])]

cues, cur = [], []
for w in words:
    cur.append(w)
    gap_next = False
    if len(cur) >= a.max_words or w["w"].endswith((".", "?", "!")):
        cues.append(cur); cur = []
if cur: cues.append(cur)

with open(a.out + ".srt", "w", encoding="utf-8") as f:
    for i, c in enumerate(cues, 1):
        f.write(f"{i}\n{ts(c[0]['s'])} --> {ts(c[-1]['e'])}\n{' '.join(x['w'] for x in c)}\n\n")
json.dump({"language": info.language, "duration": info.duration, "words": words}, open(a.out + ".words.json", "w"), ensure_ascii=False, indent=1)
print(f"lang={info.language} cues={len(cues)} words={len(words)} -> {a.out}.srt")
