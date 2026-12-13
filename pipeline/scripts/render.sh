#!/usr/bin/env bash
# Render a 1080x1920 reel: reframe (blurred background if not vertical), burn ASS subs,
# optionally mix a Persian voiceover over the original audio kept as a quiet bed.
# Usage: render.sh INPUT.mp4 SUBS.ass FONTS_DIR OUT.mp4 [VOICEOVER.mp3] [BED_VOLUME=0.18] [PREVIEW_SECONDS]
set -euo pipefail
IN="$1"; ASS="$2"; FONTS="$3"; OUT="$4"; VO="${5:-}"; BED="${6:-0.18}"; PREV="${7:-}"
T=(); [ -n "$PREV" ] && T=(-t "$PREV")
VF="[0:v]split=2[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5,eq=brightness=-0.12[bg];[b]scale=1080:1920:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,ass='${ASS}':fontsdir='${FONTS}'[v]"
if [ -n "$VO" ]; then
  ffmpeg -v error -stats -y "${T[@]}" -i "$IN" -i "$VO" -filter_complex "$VF;[0:a]volume=${BED}[o];[1:a]volume=1.0[d];[o][d]amix=inputs=2:duration=first:normalize=0[aout]" \
    -map "[v]" -map "[aout]" -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -movflags +faststart "$OUT"
else
  ffmpeg -v error -stats -y "${T[@]}" -i "$IN" -filter_complex "$VF" -map "[v]" -map 0:a? \
    -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -movflags +faststart "$OUT"
fi
echo "done -> $OUT"
