#!/usr/bin/env python3
"""Build a styled ASS file for a 1080x1920 Persian reel from a Persian SRT.
Usage: python3 make_ass.py FA.srt OUT.ass [--hook "متن هوک"] [--hook-sec 3] [--credit "@creator"]
       [--font Vazirmatn] [--size 64] [--max-chars 28] [--pos bottom|middle]
Handles RTL: wraps lines in RLM+RLE so libass/FriBidi orders mixed Persian/English correctly."""
import argparse, re

RLM, RLE = "‏", "‫"
ap = argparse.ArgumentParser()
ap.add_argument("srt"); ap.add_argument("out")
ap.add_argument("--hook"); ap.add_argument("--hook-sec", type=float, default=3.0)
ap.add_argument("--credit"); ap.add_argument("--font", default="Vazirmatn")
ap.add_argument("--size", type=int, default=64); ap.add_argument("--max-chars", type=int, default=32)
ap.add_argument("--pos", default="bottom", choices=["bottom", "middle"])
a = ap.parse_args()

def to_ass_t(t):
    h, m, rest = t.split(":"); s, ms = rest.split(",")
    return f"{int(h)}:{m}:{s}.{ms[:2]}"

def wrap(text, n):
    """Balanced wrap: as few lines as fit n chars, of near-equal length (no one-word orphan lines)."""
    words = text.split()
    if len(text) <= n: return [text]
    k = -(-len(text) // n)
    while True:
        target, lines, cur = len(text) / k, [], ""
        for w in words:
            if cur and len(cur) + 1 + len(w) > target + 4 and len(lines) < k - 1: lines.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        lines.append(cur)
        if max(map(len, lines)) <= n + 4 or k > 4: return lines
        k += 1

def rtl(line):
    return RLM + RLE + line.strip("‏‎‪‫‬")

def esc(t): return t.replace("{", "(").replace("}", ")")

marginv = 430 if a.pos == "bottom" else 820  # bottom ~400px is covered by Instagram caption/buttons
head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{a.font},{a.size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,5,2,2,70,70,{marginv},1
Style: Hook,{a.font},{int(a.size*1.25)},&H0000E5FF,&H00FFFFFF,&H00000000,&HC0000000,1,0,0,0,100,100,0,0,3,18,0,8,60,60,300,1
Style: Credit,{a.font},36,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2,1,7,60,60,190,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
blocks = re.split(r"\n\s*\n", open(a.srt, encoding="utf-8-sig").read().strip())
last_end = "0:00:00.00"
for b in blocks:
    ls = [l for l in b.splitlines() if l.strip()]
    m = next((re.match(r"(\S+)\s*-->\s*(\S+)", l) for l in ls if "-->" in l), None)
    if not m: continue
    txt = " ".join(l for l in ls[ls.index(next(l for l in ls if "-->" in l)) + 1:])
    s, e = to_ass_t(m.group(1)), to_ass_t(m.group(2)); last_end = e
    lines = wrap(esc(txt), a.max_chars)
    ev.append(f"Dialogue: 0,{s},{e},Sub,,0,0,0,,{'\\N'.join(rtl(l) for l in lines)}")
if a.hook:
    hs = a.hook_sec; hook_end = f"0:00:{int(hs):02d}.{int((hs%1)*100):02d}"
    hl = wrap(esc(a.hook), 20)
    ev.append(f"Dialogue: 1,0:00:00.00,{hook_end},Hook,,0,0,0,,{{\\fad(150,200)}}{'\\N'.join(rtl(l) for l in hl)}")
if a.credit:
    ev.append(f"Dialogue: 1,0:00:00.00,9:59:59.00,Credit,,0,0,0,,{rtl(esc(a.credit))}")
open(a.out, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")
print(f"{len(ev)} events -> {a.out}")
