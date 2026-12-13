#!/usr/bin/env python3
"""caption_lint.py - check a Persian Instagram Reel caption before posting.

Stdlib only, runs offline, free. Written for @hooshlive; check ideas adapted
from postzen-dev/instagram-agent-skill ig-caption (MIT) and
ali2000hos/persian-writing (MIT), re-implemented for Persian.

Usage:
  python3 caption_lint.py caption.txt
  python3 caption_lint.py caption.txt --keywords "ساخت عکس با هوش مصنوعی,CapCut"
Exit code 1 if any FAIL.
"""
import argparse, re, sys

LIMIT = 2200        # Instagram hard limit
CUT = 125           # roughly what the feed shows before "... more"
ORIGINAL = False
TAG_CAP = 5         # Instagram cap since Dec 2025 (was 30)

TAG_RE = re.compile(r"#[\w‌]+")
LINK_RE = re.compile(r"https?://\S+|www\.\S+|\b[a-z0-9-]+\.(?:com|io|ai|app|net|org)\b", re.I)
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
FILLER = {"#viral", "#fyp", "#explore", "#explorepage", "#foryou", "#trending", "#reels",
          "#ریلز", "#اکسپلور", "#وایرال", "#ترند", "#لایک", "#فالو"}
ASKS = [
    (r"سیو|ذخیره", "save"),
    (r"بفرست|بفرستید|شیر کن|شیرش", "send/share"),
    (r"کامنت|بنویسید|بنویس که|نظرتون", "comment"),
    (r"فالو", "follow"),
    (r"لایک", "like"),
    (r"تگ کن|تگ کنید", "tag"),
]
BAIT = [r"لایک کن", r"تگ کن", r"فالو کن(?:ید)? تا", r"تا آخر ببین", r"کامنت بذار(?:ید)? (?:بله|آره|۱)",
        r"اگه موافقی", r"دابل ?تپ"]
AI_TELLS = [r"—", r"–", r"می‌باشد", r"در دنیای امروز", r"نه تنها", r"لازم به ذکر",
            r"در راستای", r"نقش بسزایی", r"در نهایت می‌توان گفت", r"شگفت‌انگیز", r"انقلابی"]
VPN_RE = re.compile(r"فیلترشکن|وی ?پی ?ان|VPN", re.I)
CREDIT_RE = re.compile(r"منبع|کردیت|سازنده|ویدیو از|@[\w.]+")
NO_ZWNJ = re.compile(r"(?<![\w])(می|نمی) (?=[؀-ۿ])|[؀-ۿ] (ها|های|تر|ترین)(?![؀-ۿ])")


def lint(text, keywords):
    out = []
    add = lambda name, st, msg: out.append((st, name, msg))
    t = text.strip()
    lines = [l for l in t.splitlines()]
    first = lines[0] if lines else ""
    window = t[:CUT]

    add("LENGTH", "FAIL" if len(t) > LIMIT else "PASS", f"{len(t)} chars (limit {LIMIT})")
    if not first or first.startswith("#") or EMOJI_RE.match(first[:1]):
        add("FIRST LINE", "FAIL", "first line is empty, a hashtag, or starts with an emoji")
    elif re.match(r"\s*(سلام|درود|دوستان|بچه‌ها سلام)", first):
        add("FIRST LINE", "FAIL", "greeting as hook; open with the payoff or the tension")
    elif re.match(r"\s*[A-Za-z@#0-9]", first):
        add("FIRST LINE", "WARN", "starts with a Latin char: the line may render LTR; lead with a Persian word")
    else:
        add("FIRST LINE", "PASS", first[:60])
    if not re.search(r"[0-9۰-۹]|[A-Z][a-zA-Z]+", window):
        add("CONCRETE HOOK", "WARN", "no number or tool name in the visible part")
    else:
        add("CONCRETE HOOK", "PASS", "number or tool name before the cut")

    tags = TAG_RE.findall(t)
    filler = [x for x in tags if x.lower() in FILLER]
    if len(tags) > TAG_CAP:
        add("HASHTAGS", "FAIL", f"{len(tags)} tags; Instagram allows {TAG_CAP}")
    elif filler:
        add("HASHTAGS", "WARN", f"generic tags add nothing: {' '.join(filler)}")
    else:
        add("HASHTAGS", "PASS", f"{len(tags)} tags")
    if TAG_RE.search(window):
        add("TAG PLACEMENT", "WARN", "hashtag inside the visible 125 chars")

    add("LINKS", "WARN" if LINK_RE.search(t) else "PASS",
        "links are not clickable in captions: use bio or pinned comment" if LINK_RE.search(t) else "none")

    asks = sorted({name for pat, name in ASKS if re.search(pat, t)})
    if not asks:
        add("ONE ASK", "WARN", "no call to action")
    elif len(asks) > 1:
        add("ONE ASK", "WARN", f"{len(asks)} asks ({', '.join(asks)}); keep one main ask")
    else:
        add("ONE ASK", "PASS", asks[0])
    bait = [p for p in BAIT if re.search(p, t)]
    add("BAIT", "FAIL" if bait else "PASS", f"bait phrasing: {bait}" if bait else "clean")

    if ORIGINAL:
        add("CREDIT", "PASS", "original content (--original): no credit needed")
    else:
        add("CREDIT", "PASS" if CREDIT_RE.search(t) else "FAIL",
            "creator credited" if CREDIT_RE.search(t) else "no source/creator credit")
    add("VPN NOTE", "PASS" if VPN_RE.search(t) else "WARN",
        "VPN mentioned" if VPN_RE.search(t) else "no VPN note: add one if the tool is filtered or blocks Iran")

    body = TAG_RE.sub("", t)
    tells = [p for p in AI_TELLS if re.search(p, body)]
    add("AI TELLS", "WARN" if tells else "PASS", f"found: {tells}" if tells else "none")
    if re.search("[يك]", body):
        add("ARABIC CHARS", "FAIL", "Arabic ي or ك: use Persian ی and ک")
    m = NO_ZWNJ.findall(body)
    if m:
        add("ZWNJ", "WARN", "possible missing نیم‌فاصله (می‌ / ‌ها / ‌تر)")
    latin_digits = re.findall(r"(?<![A-Za-z@#._/-])\b[0-9]+\b(?![A-Za-z])", body)
    if latin_digits:
        add("DIGITS", "WARN", f"Latin digits in Persian text: {latin_digits[:5]} (use ۰-۹)")
    n_emoji = len(EMOJI_RE.findall(t))
    add("EMOJI", "WARN" if n_emoji > max(3, len(t) // 100 * 2) else "PASS", f"{n_emoji} emoji")

    for kw in [k.strip() for k in keywords if k.strip()]:
        st = "PASS" if kw.lower() in TAG_RE.sub("", t).lower() else "WARN"
        add("SEARCH TERM", st, f"'{kw}' {'in' if st == 'PASS' else 'missing from'} caption text (not just a tag)")
    return window, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--keywords", default="")
    ap.add_argument("--original", action="store_true", help="our own footage/voice: skip the credit check")
    a = ap.parse_args()
    global ORIGINAL; ORIGINAL = a.original
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    window, res = lint(text, a.keywords.split(","))
    print("\n  WHAT THE FEED SHOWS (first ~125 chars):\n  " + window.replace("\n", "\n  ") + " ... more\n")
    for st, name, msg in res:
        print(f"  {st:<4}  {name:<14} {msg}")
    fails = sum(1 for r in res if r[0] == "FAIL")
    warns = sum(1 for r in res if r[0] == "WARN")
    print(f"\n  {'NOT READY' if fails else 'READY'}: {fails} fail, {warns} warn")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
