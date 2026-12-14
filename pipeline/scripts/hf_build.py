#!/usr/bin/env python3
"""Build a HyperFrames composition (1080x1920) with animated Persian word-by-word captions,
an animated hook card and a creator credit, over a pre-made 9:16 base video.
Usage: python3 hf_build.py PROJECT_DIR BASE_9x16.mp4 FA.srt --hook "..." [--credit "Credit: @x"]
       [--words-per-group 4] [--accent "#FFD400"] [--hook-sec 3]
Persian word times are spread across each cue by character count (translation has no word timing).
Then: cd PROJECT_DIR && npx hyperframes check && npx hyperframes render --output out.mp4"""
import argparse, html, re, shutil, subprocess, os

ap = argparse.ArgumentParser()
ap.add_argument("proj"); ap.add_argument("base"); ap.add_argument("srt")
ap.add_argument("--hook"); ap.add_argument("--credit"); ap.add_argument("--hook-sec", type=float, default=3.0)
ap.add_argument("--words-per-group", type=int, default=4); ap.add_argument("--accent", default="#FFD400")
a = ap.parse_args()

def sec(t):
    h, m, s = t.replace(",", ".").split(":"); return int(h) * 3600 + int(m) * 60 + float(s)

dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.base]))
os.makedirs(os.path.join(a.proj, "assets"), exist_ok=True)
shutil.copy(a.base, os.path.join(a.proj, "assets", "base.mp4"))

groups = []
for b in re.split(r"\n\s*\n", open(a.srt, encoding="utf-8-sig").read().strip()):
    ls = [l for l in b.splitlines() if l.strip()]
    i = next((k for k, l in enumerate(ls) if "-->" in l), None)
    if i is None: continue
    s, e = [sec(x.strip()) for x in ls[i].split("-->")]
    words = " ".join(ls[i + 1:]).strip("‏‫‬ ").split()
    # split cue into groups of N words, time by character count
    total = sum(len(w) + 1 for w in words); t = s; cur = []
    for w in words:
        d = (e - s) * (len(w) + 1) / total
        cur.append((w, t, t + d)); t += d
        if len(cur) >= a.words_per_group: groups.append(cur); cur = []
    if cur: groups.append(cur)

cap_html, tweens = [], []
for gi, g in enumerate(groups):
    gs, ge = max(g[0][1], 0.15), g[-1][2]
    spans = "".join(f'<span class="w" id="g{gi}w{wi}">{html.escape(w)}</span>' for wi, (w, _, _) in enumerate(g))
    cap_html.append(f'<div id="g{gi}" class="clip cap" data-start="{gs:.2f}" data-duration="{ge - gs:.2f}" data-track-index="2"><div class="capin" id="g{gi}in" dir="rtl">{spans}</div></div>')
    tweens.append(f'tl.fromTo("#g{gi}in",{{y:40,opacity:0,scale:.92}},{{y:0,opacity:1,scale:1,duration:.18,ease:"back.out(2)"}},{gs:.2f});')
    for wi, (_, ws, we) in enumerate(g):
        tweens.append(f'tl.to("#g{gi}w{wi}",{{color:"{a.accent}",scale:1.12,duration:.08}},{ws:.2f}).to("#g{gi}w{wi}",{{color:"#fff",scale:1,duration:.08}},{max(we - .04, ws + .09):.2f});')

hook = ""
if a.hook:
    hook = f'<div id="hook" class="clip" data-start="0" data-duration="{a.hook_sec:.2f}" data-track-index="3"><div id="hookin" dir="rtl">{html.escape(a.hook)}</div></div>'
    tweens.append(f'tl.fromTo("#hookin",{{scale:.85,rotation:-2}},{{scale:1,rotation:0,duration:.25,ease:"back.out(2.2)"}},0).to("#hookin",{{scale:1.05,duration:.6,yoyo:true,repeat:1,ease:"sine.inOut"}},0.6).to("#hookin",{{opacity:0,y:-30,duration:.2}},{a.hook_sec - .3:.2f});')
credit = f'<div id="credit" class="clip" data-start="0" data-duration="{dur:.2f}" data-track-index="4">{html.escape(a.credit)}</div>' if a.credit else ""

doc = f"""<!doctype html>
<html lang="fa">
<head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="assets/gsap.min.js"></script>
<style>
@font-face {{ font-family: "Vazirmatn"; src: url("assets/fonts/Vazirmatn-Black.ttf"); font-weight: 900; }}
@font-face {{ font-family: "Vazirmatn"; src: url("assets/fonts/Vazirmatn-Bold.ttf"); font-weight: 700; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; overflow:hidden; background:#000; }}
#root {{ width:100%; height:100%; position:relative; font-family:"Vazirmatn", sans-serif; }}
#base {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }}
.cap {{ position:absolute; left:90px; right:90px; bottom:470px; display:flex; justify-content:center; }}
.capin {{ text-align:center; font-weight:900; font-size:76px; line-height:1.35; color:#fff;
  text-shadow: 0 0 6px #000, 0 4px 0 #000, 0 0 18px rgba(0,0,0,.8); -webkit-text-stroke: 3px #000; paint-order: stroke fill; }}
.w {{ display:inline-block; margin:0 .2em; }}
#hook {{ position:absolute; top:300px; left:70px; right:70px; display:flex; justify-content:center; }}
#hookin {{ background:{a.accent}; color:#000; font-weight:900; font-size:72px; line-height:1.4; padding:18px 34px;
  border-radius:22px; text-align:center; box-shadow:0 10px 0 #000; }}
#credit {{ position:absolute; top:200px; left:60px; color:#fff; font-weight:700; font-size:34px; opacity:.9; text-shadow:0 0 6px #000; direction:ltr; }}
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur:.2f}" data-width="1080" data-height="1920">
<video id="base" class="clip" src="assets/base.mp4" data-start="0" data-duration="{dur:.2f}" data-track-index="0" data-has-audio="true"></video>
{credit}
{hook}
{''.join(cap_html)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tweens)}
window.__timelines["main"] = tl; tl.seek(0);
</script>
</body></html>"""
open(os.path.join(a.proj, "index.html"), "w", encoding="utf-8").write(doc)
print(f"{len(groups)} caption groups, {dur:.1f}s -> {a.proj}/index.html")
