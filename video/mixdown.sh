#!/bin/bash
# raw.wav -> music.wav at -15 LUFS with a safety limiter
L=$(ffmpeg -hide_banner -i raw.wav -af ebur128 -f null - 2>&1 | awk '/^ +I:/{v=$2}END{print v}'); G=$(python3 -c "print(round(-15-($L),2))"); echo "raw $L LUFS, gain $G dB"
ffmpeg -v error -y -i raw.wav -af "volume=${G}dB,alimiter=limit=0.84:level=false" -ar 48000 music.wav
ffmpeg -hide_banner -i music.wav -af ebur128=peak=true -f null - 2>&1 | grep -E '^\s+(I|LRA|Peak):'
