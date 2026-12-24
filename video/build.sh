#!/bin/bash
# Draws the whole video, writes the soundtrack and saves ../media/everclay-demo.mp4 (about 20 minutes on 2 cores, no GPU needed).
set -euo pipefail; cd "$(dirname "$0")"
PORT=8125 node render.js 0-17,17-31 & a=$!
PORT=8126 node render.js 31-45,45-60 & b=$!
wait $a; wait $b
python3 music.py; bash mixdown.sh
printf "file '%s'\n" part_00.mp4 part_17.mp4 part_31.mp4 part_45.mp4 > parts.txt
ffmpeg -v error -y -f concat -safe 0 -i parts.txt -i music.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 60 -movflags +faststart master.mp4
# GitHub plays attached videos only up to 10 MB on the free plan, so the shared copy stays below that
if [ "$(stat -c %s master.mp4)" -gt 9500000 ]; then
  for p in 1 2; do ffmpeg -v error -y -i master.mp4 -c:v libx264 -preset slow -b:v 1050k -maxrate 3500k -bufsize 7000k -pass $p $([ $p = 1 ] && echo "-an -f null /dev/null" || echo "-c:a copy -movflags +faststart ../media/everclay-demo.mp4"); done
else cp master.mp4 ../media/everclay-demo.mp4; fi
bash preview.sh
