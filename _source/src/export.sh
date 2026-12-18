#!/bin/bash
set -euo pipefail
ffmpeg -v error -y -i out/silent.mp4 -i out/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -movflags +faststart -metadata title="allat for ONE mark 😭🙏🥀" PhysReel3-v3.mp4
ffmpeg -v error -y -ss 0.35 -i PhysReel3-v3.mp4 -frames:v 1 -q:v 1 Cover-v3.jpg
ffmpeg -v error -y -i PhysReel3-v3.mp4 -vf "fps=1/1.25,scale=243:432,tile=5x4" -frames:v 1 -q:v 2 out/final-v3.jpg
ffmpeg -v error -y -ss 17.7 -i PhysReel3-v3.mp4 -vf scale=720:1280 -c:v libx264 -crf 16 -preset fast -c:a aac -b:a 256k -movflags +faststart Ending-v3.mp4
