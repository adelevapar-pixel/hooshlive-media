#!/usr/bin/env python3
"""Free pronunciation check for Persian TTS: transcribe the synthesized audio with faster-whisper
(runs locally) and compare it with the script text. Low score = the voice mispronounces something.
Model: Systran/faster-whisper-small, fetched with curl from huggingface.co (allowed host in the
"Persian reels agent" environment) into $WHISPER_DIR (default /tmp/wm-small). ~480 MB, one time per run.
Usage as module: Checker().score("a.mp3", "متن") -> 0..1     CLI: voicecheck.py a.mp3 "متن" """
import difflib, os, re, subprocess, sys, wave

DIR = os.environ.get("WHISPER_DIR", "/tmp/wm-small")
FILES = ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]

def norm(s):
    s = s.replace("ي", "ی").replace("ك", "ک").replace("ۀ", "ه").replace("ة", "ه")
    s = re.sub("[ً-ٟ‌‏‎ـ]", "", s)         # harakat, ZWNJ, marks, tatweel
    s = re.sub(r"[^\w\s]|_", " ", s)
    return re.sub(r"\s+", "", s).lower()

def ensure_model():
    os.makedirs(DIR, exist_ok=True)
    for f in FILES:
        p = os.path.join(DIR, f)
        if not os.path.exists(p) or os.path.getsize(p) < 100:
            subprocess.run(["curl", "-sSLf", "--retry", "3", "-o", p,
                            f"https://huggingface.co/Systran/faster-whisper-small/resolve/main/{f}"], check=True)

class Checker:
    def __init__(self):
        ensure_model()
        from faster_whisper import WhisperModel
        import numpy as np
        self.np = np; self.m = WhisperModel(DIR, compute_type="int8")
    def transcribe(self, audio):
        wav = audio + ".16k.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", audio, "-ar", "16000", "-ac", "1", wav], check=True)
        w = wave.open(wav); a = self.np.frombuffer(w.readframes(w.getnframes()), dtype=self.np.int16).astype(self.np.float32) / 32768
        seg, _ = self.m.transcribe(a, language="fa", beam_size=5)
        return " ".join(s.text.strip() for s in seg)
    def score(self, audio, target):
        heard = self.transcribe(audio)
        return difflib.SequenceMatcher(None, norm(heard), norm(target)).ratio(), heard

if __name__ == "__main__":
    sc, heard = Checker().score(sys.argv[1], sys.argv[2]); print(f"{sc:.2f}  heard: {heard}")
