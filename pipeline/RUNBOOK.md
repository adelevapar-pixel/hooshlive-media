# @hooshlive daily run (fully automatic)

The person who owns @hooshlive wants **zero action from them**: no approvals, no buttons.
Each scheduled run follows this file from top to bottom and publishes on its own.
Report in Persian. Times are **Asia/Tehran (UTC+03:30, no DST)**.

## Hard rules
1. Publish ONLY to Buffer channel `6b1e55c6ce80d47a49996f51` (org `6b1e554ccc529a4dd7785b07`, @hooshlive).
   **Never touch jacuzzi.birivan** (vidIQ, Windsor or anywhere). Never use vidIQ, Windsor, Supermetrics,
   HeyGen or anything that spends credits. Free tools only.
2. **Original content only** (Instagram originality rule, April 2026: pages of reposted clips get no
   non-follower reach). Every reel = our own Persian voiceover + our own animated visuals made with
   `scripts/make_explainer.py`. Never download or reuse someone else's video footage.
3. Publish straight away, never as a draft: `create_post` with `mode: customScheduled`, `dueAt` with
   `+03:30`, `schedulingType: automatic`. Never `addToQueue`/`shareNext` (channel tz may be Berlin).
   No Trial Reels for now (need 200+ followers and Buffer's API has no trial field).
4. Never `delete_post`/`edit_post` existing posts. Buffer free plan: max 10 scheduled posts; if 8+ are
   scheduled, skip making a new reel and only do the metrics review.
5. One reel per day at **21:00 Tehran** (Thursday may use 21:30), one story at **18:00 Tehran**.
   If the slot for today has already passed or is under 30 min away, use tomorrow's slot.
   Never two posts within 4 hours of each other in the same type.
6. Skip light/promotional posts on Iranian national mourning days (Tasua, Ashura, Arbaeen,
   Shahadat-e Hazrat-e Ali, 28 Safar etc.): check the Persian calendar for the target date; if it is one,
   schedule for the next normal day.

## LEAN MODE (default — the owner is worried about credit use; every run follows this)
Goal: same daily output (reel 21:00 + story 18:00), minimum tokens. Do NOT re-read old reels, skills, or whole threads.
- **Read only** this file and `pipeline/STATE.md`. Do not open the skills folders or the explore/scheduler/caption skills;
  their rules are already summarized below.
- **Tool output**: always quiet (`pip install -q`, `git clone -q`, `ffmpeg -loglevel error`, `| tail -5` on renders and
  uploads). Never `cat` the whole render log; only grep `WARNING|Error`.
- **Searches**: at most ONE WebSearch (verify the backlog topic: name, free tier, one key step). No topic hunting, no yt-dlp.
- **Metrics**: only on **Sundays** (Tehran): one `list_posts` (sent, last 7 days, includeMetrics) → 3 lines in STATE.md.
  Other days skip step 1 entirely; a single cheap `list_posts` (status scheduled, no metrics) is enough for rule 4 and slots.
- **Topic**: pop the first item of the STATE.md backlog. No research phase.
- **Retries**: render at most 2 times total, voice-fix at most 1 time (scene rewrite), one frame-check pass (3 frames, not 5).
  If still failing: publish the best version only if it passes the gates, else skip the day and report why. Never loop.
- **Skip the separate explore-optimizer skill**: use the minimum gates in step 6 as a checklist in your head.
- **Finish**: update STATE.md (covered topic, pop backlog, metrics date), commit it with the reel, push. Report in ≤8 Persian lines.
- Reuse: story via `make_story.py` (one command); script JSON — copy the previous day's `reels/*.json` structure.

## 0. Setup (each run, ~1 min)
```bash
cd ~ ; [ -d hooshlive-media ] || git clone -q https://github.com/adelevapar-pixel/hooshlive-media
cd hooshlive-media && git fetch -q origin
[ -d pipeline ] || git checkout origin/claude/project-thread-qnh9vz -- pipeline   # until merged to main
git checkout -q origin/claude/project-thread-qnh9vz -- pipeline/STATE.md 2>/dev/null
pip install -q edge-tts 2>&1 | tail -1
```
edge-tts needs the proxy: `make_explainer.py` passes `--proxy $HTTPS_PROXY` itself.
Chromium for HyperFrames is at `/opt/pw-browsers` (found automatically).

## 1. Metrics review — WEEKLY ONLY (Sundays), see LEAN MODE
Top reel, weakest reel, one concrete change; write 3 lines into STATE.md.

## 2. Topic — from STATE.md backlog
Take the first backlog item; ONE WebSearch to confirm name, free tier, VPN need, 2-3 steps. Drop any claim the search does not
confirm; if the tool turned out paid/blocked, take the next backlog item. Must be explainable in 20-35 s.

## 3. Write the script (spoken Persian that the free voices read correctly)
Write `work/script.json` for `make_explainer.py` (format in that script's docstring).
**Voice lesson (2026-12-13: the first reel's voiceover was reported as mispronounced and awkward):**
the free Edge fa-IR voices read *standard / semi-formal written Persian* well and mangle slang and loanwords.
- `vo` in semi-formal spoken style: «دارید، بروید، می‌خواهد، را» not «داری، برو، میخواد، رو». Short sentences
  (max ~12 words), commas at natural pauses, one idea each, every sentence ends with a period or «؟».
- Never put English/loanwords in `vo` that the voice garbles: آپلود (use «بارگذاری کنید»), آدیو اورویو / صوتی
  (say «دکمه‌ی ساخت پادکست»), «کل» (use «همه‌ی»), «توضیح» (use «خلاصه / شرح»). Put the exact English UI name in the
  scene `body` text on screen instead. Tool names: say the Persian reading («نوت‌بوک گوگل», «چت جی‌پی‌تی»); the script
  already swaps common ones (see PRON in make_explainer.py); add more with `"pron": {"Word": "خوانش"}` in the JSON.
- Numbers as words in `vo` («صد صفحه‌ای», «سه ابزار»), digits only on screen.
- On-screen `title`/`body` can stay colloquial and short; only the spoken text must be formal-ish.
- hook: 4-9 words, curiosity gap or bold claim, true. 4-6 scenes: problem, what it is, 2-3 steps, gotcha (VPN/limit),
  cta (one ask matching the content). Total voice 20-40 s.
- `make_explainer.py` synthesizes every scene with both voices, transcribes the audio with a local whisper
  (`voicecheck.py`, free, ~480 MB model fetched from huggingface.co) and keeps the voice that reads the script best.
  Read its output: any `WARNING scene N: voice score < 0.60` means rewrite that scene's `vo` with simpler words and
  re-run. (`NO_VOICECHECK=1` skips the check if huggingface.co is unreachable.)

## 4. Render
```bash
mkdir -p work && python3 pipeline/scripts/make_explainer.py work/script.json work/reel.mp4 --work /tmp/reelwork
```
(~2-3 min). Then grab 3 frames (start, middle, end) (`ffmpeg -ss T -i work/reel.mp4 -frames:v 1 fT.png`), hstack them and
LOOK at them: Persian text in the right order, nothing cut off, captions readable, no empty screen.
Fix the script and re-render once if needed (max 2 renders). Check `ffprobe`: 1080x1920, h264, aac, 15-60 s.

## 5. Caption (persian-reels-caption rules)
- First line = hook that fits before «... more» (~125 chars).
- Colloquial Persian; ZWNJ (می‌شه)، Persian digits، ی/ک فارسی، no em dash, no «می‌باشد».
- Body: what it is → numbered steps (۱. ۲. ۳.) → VPN/limit note → ONE ask → `#هوش_لایو` + max 5 hashtags
  total (2-3 specific Persian tags + 1 English tool tag). No links, no #fyp/#viral/#اکسپلور.
- Put 1-2 Persian search phrases naturally in the text.
- `python3 pipeline/scripts/caption_lint.py work/caption.txt --keywords "phrase,ToolName" --original` must have no FAIL (a site address the viewer types is an accepted LINKS warning).

## 6. Explore gate (hooshlive-explore-optimizer)
No separate skill (lean mode). Gates: original (G1: our own visuals+voice ✔),
hook text on screen at 0 s, no watermark of other apps, length 15-60 s, caption lint READY, on-niche (AI tools).
Score must be >= 70/100; otherwise fix the weakest item and re-render once.

## 7. Host the video + publish the reel
1. Commit `reels/YYYY-MM-DD-slug.mp4` (+ `reels/YYYY-MM-DD-slug.json` script and `.txt` caption) to the
   branch this session is allowed to push to, push it, and use
   `https://raw.githubusercontent.com/adelevapar-pixel/hooshlive-media/<branch>/reels/<file>`.
   Check the URL with `curl -sI` (200, video/mp4 or octet-stream).
   If push or the URL fails: use Buffer `upload_asset` with `file` (name+size) and PUT the file to the
   returned upload URL instead.
2. `upload_asset` (org above, url = raw link) → wait until `list_assets` says ready.
3. `create_post`: channelId above, schedulingType automatic, mode customScheduled,
   dueAt `YYYY-MM-DDT21:00:00+03:30`, text = caption, assets `[{video:{id}}]`,
   metadata.instagram `{type: "reel", shouldShareToFeed: true}`. Confirm status `scheduled`.

## 8. Story
Use make_story.py (look: white bg, red dot):
```bash
python3 pipeline/scripts/make_story.py work/story.png --kicker "نکته‌ی امروز" --title "<short teaser of today's reel>" \
   --body "<one line value>" --tool "<ToolName>" --footer "ریلز کاملش امشب ساعت ۹ تو پیج"
```
Look at it, commit+push `stories/YYYY-MM-DD.png` the same way, `upload_asset`, then `create_post` with
metadata.instagram `{type: "story", shouldShareToFeed: false}`, image asset (altText in Persian),
customScheduled `T18:00:00+03:30` (story before the reel teases it). If today's 18:00 has passed, schedule the
story for 21:15 the same evening instead and change the footer to «ریلز جدید تو پیج».

## 9. Report (Persian, short)
Tool/topic, Tehran times scheduled, Buffer post ids, raw video URL, explore score, and the
metrics-review takeaway. If anything failed, say exactly which step and why.
