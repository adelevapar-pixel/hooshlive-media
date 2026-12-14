#!/usr/bin/env python3
"""Free Persian voiceover (no credits).
  edge  : Microsoft Edge read-aloud voices, free, needs internet.  pip install edge-tts
          voices: fa-IR-FaridNeural (male), fa-IR-DilaraNeural (female)
  piper : fully offline, open source.  pip install piper-tts
          voice files (download once): huggingface.co/rhasspy/piper-voices/tree/main/fa/fa_IR
          e.g. fa_IR-gyro-medium.onnx (+ .onnx.json), fa_IR-amir-medium.onnx
Usage: python3 tts.py SCRIPT.txt OUT.mp3 [--engine edge|piper] [--voice fa-IR-FaridNeural | path/to/model.onnx]
                      [--rate +10%] [--fit SECONDS]
--fit speeds the audio up (max 1.35x) so it ends before the clip does."""
import argparse, subprocess, sys, tempfile, os

ap = argparse.ArgumentParser()
ap.add_argument("script"); ap.add_argument("out")
ap.add_argument("--engine", default="edge", choices=["edge", "piper"])
ap.add_argument("--voice"); ap.add_argument("--rate", default="+0%")
ap.add_argument("--fit", type=float)
a = ap.parse_args()
text = open(a.script, encoding="utf-8").read().strip()
tmp = tempfile.mkdtemp()
raw = os.path.join(tmp, "raw.wav" if a.engine == "piper" else "raw.mp3")

if a.engine == "edge":
    subprocess.run(["edge-tts", "--voice", a.voice or "fa-IR-FaridNeural", f"--rate={a.rate}",
                    "--file", a.script, "--write-media", raw], check=True)
else:
    if not a.voice: sys.exit("piper needs --voice path/to/fa_IR-....onnx")
    subprocess.run(["piper", "--model", a.voice, "--output_file", raw], input=text.encode(), check=True)

dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", raw]))
tempo = 1.0
if a.fit and dur > a.fit:
    tempo = min(dur / a.fit, 1.35)
    if dur / a.fit > 1.35: print(f"warning: script too long ({dur:.1f}s for {a.fit:.1f}s); shorten it", file=sys.stderr)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"atempo={tempo:.3f},loudnorm=I=-16:TP=-1.5",
                "-ar", "44100", "-b:a", "192k", a.out], check=True)
print(f"{a.out}: {dur/tempo:.1f}s (tempo {tempo:.2f})")
