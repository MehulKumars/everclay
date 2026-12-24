#!/bin/bash
# Short silent loop for the README, cut from master.mp4
set -euo pipefail; cd "$(dirname "$0")"; S=master.mp4; W=${W:-800}; FPS=${FPS:-12}; C=${C:-128}
f=""; n=0
for r in 0.6:1.9 8.0:10.2 18.4:20.6 24.0:26.7 29.0:31.0 41.4:44.0; do
  f+="[0:v]trim=${r%:*}:${r#*:},setpts=PTS-STARTPTS,fps=$FPS,scale=$W:-2:flags=lanczos[v$n];"; n=$((n+1)); done
for i in $(seq 0 $((n-1))); do f+="[v$i]"; done
ffmpeg -v error -y -i $S -filter_complex "$f concat=n=$n:v=1,split[a][b];[a]palettegen=max_colors=$C:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" -loop 0 ../media/everclay-demo.gif
