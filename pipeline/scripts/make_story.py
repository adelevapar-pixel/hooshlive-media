#!/usr/bin/env python3
"""Make a 1080x1920 @hooshlive Story image (brand look, Persian RTL text via Pillow+raqm).
Usage: python3 make_story.py OUT.png --kicker "نکته‌ی امروز" --title "..." [--body "..."] [--tool "NotebookLM"]
       [--footer "ریلز کاملش تو پیج 👆"]
Keep the top 250 px and bottom 300 px free of key text (Story UI)."""
import argparse, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(HERE, "..", "fonts")
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--kicker", default="نکته‌ی امروز"); ap.add_argument("--title", required=True)
ap.add_argument("--body", default=""); ap.add_argument("--tool", default=""); ap.add_argument("--footer", default="ریلز کاملش رو تو پیج ببین")
a = ap.parse_args()
W, H = 1080, 1920
img = Image.new("RGB", (W, H), "#0b0820")
glow = Image.new("RGB", (W, H), "#0b0820"); g = ImageDraw.Draw(glow)
g.ellipse((-300, -200, 700, 800), fill="#7b2ff7"); g.ellipse((450, 1200, 1400, 2200), fill="#00a8cc")
img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(160)), .7)
d = ImageDraw.Draw(img)
def font(w, s): return ImageFont.truetype(os.path.join(F, f"Vazirmatn-{w}.ttf"), s)
def wrap(text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f, direction="rtl") <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines
def block(text, f, y, fill, gap=1.35):
    for ln in wrap(text, f, W - 160):
        w = d.textlength(ln, font=f, direction="rtl")
        d.text(((W - w) / 2, y), ln, font=f, fill=fill, direction="rtl", stroke_width=2, stroke_fill="#000")
        y += int(f.size * gap)
    return y
d.text((118, 300), "@hooshlive", font=font("Bold", 40), fill="#ffffff")
d.ellipse((80, 318, 104, 342), fill="#ff3b3b")
if a.tool:
    tf = font("Black", 44); tw = d.textlength(a.tool, font=tf)
    d.rounded_rectangle((W - 80 - tw - 60, 290, W - 80, 360), 35, fill="#7b2ff7"); d.text((W - 80 - tw - 30, 296), a.tool, font=tf, fill="#fff")
kf = font("Black", 56); kw = d.textlength(a.kicker, font=kf, direction="rtl")
d.rounded_rectangle(((W - kw) / 2 - 40, 520, (W + kw) / 2 + 40, 620), 24, fill="#FFD400")
d.text(((W - kw) / 2, 528), a.kicker, font=kf, fill="#000", direction="rtl")
y = block(a.title, font("Black", 96), 720, "#ffffff")
if a.body: y = block(a.body, font("Bold", 58), y + 50, "#cfe9ff", 1.5)
block(a.footer, font("Bold", 50), 1500, "#FFD400")
img.save(a.out); print("saved", a.out)
