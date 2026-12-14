#!/usr/bin/env python3
"""Make an ORIGINAL @hooshlive explainer reel (1080x1920, 30 fps) from a JSON script:
our own Persian voiceover (free edge-tts, Piper fallback), our own animated visuals
(HyperFrames, local render), word-group karaoke captions, brand look. No third-party footage.

Usage: python3 make_explainer.py script.json OUT.mp4 [--work /tmp/reelwork]

script.json:
{
  "hook": "۴-۹ word curiosity hook (on screen 0-3 s)",
  "tool": "NotebookLM",                      # tool name, shown as a pill (English)
  "voice": "fa-IR-FaridNeural",              # or fa-IR-DilaraNeural
  "scenes": [                                # 4-7 scenes; one idea each
    {"title": "big on-screen line (<= 28 chars)", "body": "optional 2nd line (<= 40 chars)",
     "vo": "what the narrator says in this scene (1-2 short colloquial sentences)"},
    ...
  ],
  "cta": "optional last-scene text, e.g. سیوش کن که یادت نره"
}
Needs: ffmpeg, node 22+, chromium (Playwright's), pip edge-tts. Network: speech.platform.bing.com
(through the proxy) or a Piper fa_IR model in $PIPER_MODEL.
"""
import argparse, html, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")
ACCENT = "#FFD400"

ap = argparse.ArgumentParser()
ap.add_argument("script"); ap.add_argument("out"); ap.add_argument("--work", default="/tmp/reelwork")
ap.add_argument("--words-per-group", type=int, default=3)
a = ap.parse_args()
S = json.load(open(a.script, encoding="utf-8"))
W = a.work; os.makedirs(W, exist_ok=True)

def run(*c, **k): return subprocess.run(c, check=True, **k)
def dur(p): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]))
def sec(t):
    h, m, s = t.replace(",", ".").split(":"); return int(h) * 3600 + int(m) * 60 + float(s)

# ---------- 1. voiceover per scene ----------
# Edge fa-IR voices read formal written Persian best and mangle some loanwords (آپلود, آدیو اورویو, صوتی...).
# So: (a) the script should be semi-formal spoken Persian (see RUNBOOK), (b) PRON swaps risky words,
# (c) every scene is synthesized with both voices and checked by a local whisper; the better voice wins.
PRON = {"آپلود": "بارگذاری", "آپلودش": "بارگذاری‌اش", "دانلود": "بارگیری", "اپلیکیشن": "برنامه",
        "ChatGPT": "چت جی‌پی‌تی", "GPT": "جی‌پی‌تی", "PDF": "پی‌دی‌اف", "AI": "ای‌آی", "NotebookLM": "نوت‌بوک گوگل",
        "Gemini": "جمینای", "Claude": "کلود", "Midjourney": "میدجرنی", "CapCut": "کپ‌کات", "Canva": "کانوا"}
PRON.update(S.get("pron", {}))
def fix(t):
    for k, v in PRON.items(): t = re.sub(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])", v, t) if k.isascii() else t.replace(k, v)
    return t
VOICES = ["fa-IR-DilaraNeural", "fa-IR-FaridNeural"]
if S.get("voice") in VOICES: VOICES.remove(S["voice"]); VOICES.insert(0, S["voice"])
proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
scenes = S["scenes"]
if S.get("cta"): scenes = scenes + [{"title": S["cta"], "body": "", "vo": S.get("cta_vo", S["cta"]), "cta": True}]

def synth(i, voice, text):
    txt = os.path.join(W, f"vo{i}_{voice[-12:-6]}.txt"); open(txt, "w", encoding="utf-8").write(text)
    mp3, vtt = txt[:-4] + ".mp3", txt[:-4] + ".srt"
    for attempt in range(3):
        cmd = ["edge-tts", "-v", voice, "--rate=-3%", "-f", txt, "--write-media", mp3, "--write-subtitles", vtt]
        if proxy: cmd[1:1] = ["--proxy", proxy]
        if subprocess.run(cmd, capture_output=True).returncode == 0 and os.path.getsize(mp3) > 1000: return mp3, vtt
    return None, None

texts = [fix(sc["vo"].strip()) for sc in scenes]
chk = None
if not os.environ.get("NO_VOICECHECK"):
    try:
        sys.path.insert(0, HERE); from voicecheck import Checker; chk = Checker()
    except Exception as e: print("voice check unavailable:", e, file=sys.stderr)
results = {}
for v in (VOICES if chk else VOICES[:1]):
    results[v] = [synth(i, v, texts[i]) for i in range(len(scenes))]
best, scores = VOICES[0], {}
if chk:
    for v, outs in results.items():
        scores[v] = [chk.score(m, texts[i])[0] if m else 0 for i, (m, _) in enumerate(outs)]
        print(v, " ".join(f"{x:.2f}" for x in scores[v]), "mean", f"{sum(scores[v]) / len(scores[v]):.2f}")
    best = max(scores, key=lambda v: sum(scores[v]) / len(scores[v]))
    for i, x in enumerate(scores[best]):
        if x < 0.6: print(f"WARNING scene {i}: voice score {x:.2f}, rewrite it (simpler/formal words): {texts[i]}", file=sys.stderr)
voice = best
outs = results[voice]
timeline, cues, t = [], [], 0.0
PAD = 0.35
for i, sc in enumerate(scenes):
    mp3, vtt = outs[i]
    if not mp3:
        model = os.environ.get("PIPER_MODEL")
        if not model: sys.exit("edge-tts failed and no PIPER_MODEL set")
        wav = os.path.join(W, f"vo{i}.wav"); mp3 = os.path.join(W, f"vo{i}.mp3"); vtt = os.path.join(W, f"vo{i}.srt")
        run("piper", "--model", model, "--output_file", wav, input=texts[i].encode())
        run("ffmpeg", "-v", "error", "-y", "-i", wav, mp3)
        open(vtt, "w").write(f"1\n00:00:00,000 --> 00:00:{min(dur(mp3),59.9):06.3f}\n{texts[i]}\n".replace(".", ",", 1))
    d = dur(mp3)
    for b in re.split(r"\n\s*\n", open(vtt, encoding="utf-8-sig").read().strip()):
        ls = [l for l in b.splitlines() if l.strip()]
        k = next((j for j, l in enumerate(ls) if "-->" in l), None)
        if k is None: continue
        s_, e_ = [sec(x.strip()) for x in ls[k].split("-->")]
        cues.append((t + s_, t + min(e_, d), " ".join(ls[k + 1:])))
    lead = 0.25 if i == 0 else 0.0
    timeline.append((t, t + d + PAD + lead, sc, mp3, lead))
    t += d + PAD + lead
total = t + 0.4

# concat audio with exact offsets
inputs, filt = [], []
for i, (s, e, sc, mp3, lead) in enumerate(timeline):
    inputs += ["-i", mp3]; ms = int((s + lead) * 1000)
    filt.append(f"[{i}:a]adelay={ms}|{ms},apad[a{i}]")
mix = "".join(f"[a{i}]" for i in range(len(timeline)))
vo = os.path.join(W, "vo.m4a")
run("ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
    ";".join(filt) + f";{mix}amix=inputs={len(timeline)}:normalize=0,atrim=0:{total:.2f},loudnorm=I=-15:TP=-1.5[o]",
    "-map", "[o]", "-ar", "44100", "-c:a", "aac", "-b:a", "192k", vo)
# shift cues for scene 0 lead
cues = [(s + (0.25 if s < timeline[0][1] else 0), e + (0.25 if s < timeline[0][1] else 0), x) for s, e, x in cues]
with open(os.path.join(W, "fa.srt"), "w", encoding="utf-8") as f:
    def ts(x): h = int(x // 3600); m = int(x % 3600 // 60); return f"{h:02d}:{m:02d}:{x % 60:06.3f}".replace(".", ",")
    for n, (s, e, x) in enumerate(cues, 1): f.write(f"{n}\n{ts(s)} --> {ts(e)}\n{x}\n\n")

# ---------- 2. HyperFrames composition ----------
proj = os.path.join(W, "hf")
if not os.path.exists(os.path.join(proj, "package.json")):
    run("npx", "-y", "hyperframes@0.10.40", "init", proj, "--skip-skills", stdin=subprocess.DEVNULL, env={**os.environ, "DO_NOT_TRACK": "1"})
os.makedirs(os.path.join(proj, "assets", "fonts"), exist_ok=True)
for fn in ("Vazirmatn-Black.ttf", "Vazirmatn-Bold.ttf"): shutil.copy(os.path.join(FONTS, fn), os.path.join(proj, "assets", "fonts", fn))
gsap = os.path.join(W, "node_modules", "gsap", "dist", "gsap.min.js")
if not os.path.exists(gsap): run("npm", "i", "--silent", "--prefix", W, "gsap@3")
shutil.copy(gsap, os.path.join(proj, "assets", "gsap.min.js"))

E = html.escape
els, tw = [], []
# animated background blobs + progress bar + watermark + tool pill (whole video)
tw.append(f'tl.fromTo("#b1",{{x:-120,y:-80}},{{x:160,y:220,duration:{total:.2f},ease:"sine.inOut"}},0);')
tw.append(f'tl.fromTo("#b2",{{x:120,y:120}},{{x:-200,y:-160,duration:{total:.2f},ease:"sine.inOut"}},0);')
tw.append(f'tl.fromTo("#bar",{{scaleX:0}},{{scaleX:1,duration:{total:.2f},ease:"none"}},0);')
tool = S.get("tool", "")
for i, (s, e, sc, _, lead) in enumerate(timeline):
    n = "" if sc.get("cta") else f'<div class="num">{str(i).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))}</div>' if i > 0 else ""
    body = f'<div class="body" id="s{i}b" dir="auto">{E(sc.get("body", ""))}</div>' if sc.get("body") else ""
    cls = "scene cta" if sc.get("cta") else "scene"
    els.append(f'<div id="s{i}" class="clip {cls}" data-start="{s:.2f}" data-duration="{e - s:.2f}" data-track-index="1">'
               f'{n}<div class="title" id="s{i}t" dir="rtl">{E(sc["title"])}</div>{body}</div>')
    tw.append(f'tl.fromTo("#s{i}t",{{y:60,opacity:0,scale:.9}},{{y:0,opacity:1,scale:1,duration:.32,ease:"back.out(2)"}},{s + .02:.2f});')
    if sc.get("body"):
        tw.append(f'tl.fromTo("#s{i}b",{{y:40,opacity:0}},{{y:0,opacity:1,duration:.3,ease:"power3.out"}},{s + .25:.2f});')
    mid = s + (e - s) / 2
    tw.append(f'tl.to("#s{i}t",{{scale:1.04,duration:.25,yoyo:true,repeat:1,ease:"sine.inOut"}},{mid:.2f});')
    if i < len(timeline) - 1:
        tw.append(f'tl.to("#s{i}",{{opacity:0,x:-80,duration:.18,ease:"power2.in"}},{e - .2:.2f});')
hook = S.get("hook")
if hook:
    els.append(f'<div id="hook" class="clip" data-start="0" data-duration="3" data-track-index="3"><div id="hookin" dir="rtl">{E(hook)}</div></div>')
    tw.append('tl.fromTo("#hookin",{scale:.85,rotation:-2},{scale:1,rotation:0,duration:.25,ease:"back.out(2.2)"},0).to("#hookin",{opacity:0,y:-30,duration:.2},2.7);')
# captions in groups
gi = 0
for s, e, x in cues:
    words = x.strip("‏‫‬ ").split()
    if not words: continue
    tot = sum(len(w) + 1 for w in words); tt = s; cur = []; groups = []
    for w in words:
        d = (e - s) * (len(w) + 1) / tot; cur.append((w, tt, tt + d)); tt += d
        if len(cur) >= a.words_per_group: groups.append(cur); cur = []
    if cur: groups.append(cur)
    for g in groups:
        gs, ge = max(g[0][1], .1), g[-1][2]
        spans = "".join(f'<span class="w" id="g{gi}w{k}">{E(w)}</span>' for k, (w, _, _) in enumerate(g))
        els.append(f'<div id="g{gi}" class="clip cap" data-start="{gs:.2f}" data-duration="{ge - gs:.2f}" data-track-index="2"><div class="capin" id="g{gi}in" dir="rtl">{spans}</div></div>')
        tw.append(f'tl.fromTo("#g{gi}in",{{y:24,opacity:0}},{{y:0,opacity:1,duration:.12,ease:"power2.out"}},{gs:.2f});')
        for k, (_, ws, we) in enumerate(g):
            tw.append(f'tl.to("#g{gi}w{k}",{{color:"{ACCENT}",duration:.06}},{ws:.2f}).to("#g{gi}w{k}",{{color:"#fff",duration:.06}},{max(we - .03, ws + .07):.2f});')
        gi += 1

pill = f'<div id="pill" class="clip" data-start="0" data-duration="{total:.2f}" data-track-index="4">{E(tool)}</div>' if tool else ""
doc = f"""<!doctype html>
<html lang="fa"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="assets/gsap.min.js"></script>
<style>
@font-face {{ font-family:"Vazirmatn"; src:url("assets/fonts/Vazirmatn-Black.ttf"); font-weight:900; }}
@font-face {{ font-family:"Vazirmatn"; src:url("assets/fonts/Vazirmatn-Bold.ttf"); font-weight:700; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html,body {{ width:1080px; height:1920px; overflow:hidden; background:#0b0820; }}
#root {{ width:100%; height:100%; position:relative; overflow:hidden; font-family:"Vazirmatn",sans-serif;
  background:linear-gradient(160deg,#1a0b3d 0%,#0b0820 45%,#062a3a 100%); }}
.blob {{ position:absolute; width:900px; height:900px; border-radius:50%; filter:blur(120px); opacity:.55; }}
#b1 {{ background:#7b2ff7; top:-200px; left:-250px; }}
#b2 {{ background:#00d4ff; bottom:-250px; right:-300px; opacity:.4; }}
#grid {{ position:absolute; inset:0; background-image:linear-gradient(rgba(255,255,255,.05) 1px,transparent 1px),
  linear-gradient(90deg,rgba(255,255,255,.05) 1px,transparent 1px); background-size:90px 90px; }}
.scene {{ position:absolute; left:80px; right:80px; top:560px; height:700px; display:flex; flex-direction:column;
  align-items:center; justify-content:center; gap:40px; text-align:center; }}
.num {{ width:110px; height:110px; border-radius:50%; background:{ACCENT}; color:#000; font-weight:900; font-size:64px;
  display:flex; align-items:center; justify-content:center; box-shadow:0 8px 0 #000; }}
.title {{ color:#fff; font-weight:900; font-size:92px; line-height:1.3; text-shadow:0 6px 24px rgba(0,0,0,.6); }}
.body {{ color:#cfe9ff; font-weight:700; font-size:56px; line-height:1.45; background:rgba(255,255,255,.08);
  border:2px solid rgba(255,255,255,.18); border-radius:28px; padding:20px 36px; }}
.cta .title {{ color:{ACCENT}; font-size:100px; }}
.cap {{ position:absolute; left:90px; right:150px; bottom:470px; display:flex; justify-content:center; }}
.capin {{ text-align:center; font-weight:900; font-size:62px; line-height:1.35; color:#fff;
  -webkit-text-stroke:3px #000; paint-order:stroke fill; text-shadow:0 4px 0 #000; }}
.w {{ display:inline-block; margin:0 .18em; }}
#hook {{ position:absolute; top:300px; left:70px; right:70px; display:flex; justify-content:center; }}
#hookin {{ background:{ACCENT}; color:#000; font-weight:900; font-size:70px; line-height:1.4; padding:18px 34px;
  border-radius:22px; text-align:center; box-shadow:0 10px 0 #000; }}
#pill {{ position:absolute; top:205px; right:80px; background:linear-gradient(90deg,#7b2ff7,#00d4ff); color:#fff;
  font-weight:900; font-size:40px; padding:10px 30px; border-radius:999px; direction:ltr; }}
#wm {{ position:absolute; top:212px; left:80px; color:rgba(255,255,255,.85); font-weight:700; font-size:36px; direction:ltr; }}
#wm b {{ color:#ff3b3b; }}
#bar {{ position:absolute; left:0; bottom:0; width:100%; height:12px; background:{ACCENT}; transform-origin:right center; }}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.2f}" data-width="1080" data-height="1920">
<div class="blob" id="b1"></div><div class="blob" id="b2"></div><div id="grid"></div>
<div id="wm"><b>●</b> @hooshlive</div><div id="bar"></div>
{pill}
{chr(10).join(els)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tw)}
window.__timelines["main"] = tl; tl.seek(0);
</script></body></html>"""
open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(doc)

# ---------- 3. render + mux ----------
env = {**os.environ, "DO_NOT_TRACK": "1", "HYPERFRAMES_NO_TELEMETRY": "1"}
chrome = "/opt/pw-browsers/chromium"
if os.path.isdir(chrome):
    for root, _, files in os.walk(chrome):
        if "chrome" in files: env.setdefault("PUPPETEER_EXECUTABLE_PATH", os.path.join(root, "chrome")); break
silent = os.path.join(W, "silent.mp4")
run("npx", "-y", "hyperframes@0.10.40", "render", "--output", silent, cwd=proj, env=env, stdin=subprocess.DEVNULL)
run("ffmpeg", "-v", "error", "-y", "-i", silent, "-i", vo, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
    "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out)
print(f"done -> {a.out} ({dur(a.out):.1f}s, {len(timeline)} scenes, {gi} caption groups)")
