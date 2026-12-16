#!/bin/sh
# Regenerates the spoken n-back letters in saltus/sounds (needs espeak-ng and ffmpeg).
cd "$(dirname "$0")/../saltus/sounds" || exit 1
for l in C H K L Q R S T; do
  espeak-ng -v en-us -s 150 -p 40 -w /tmp/l.wav "$l"
  ffmpeg -loglevel error -y -i /tmp/l.wav -af "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-18:TP=-2,apad=pad_dur=0.12" -ar 44100 -ac 1 -c:a pcm_s16le "$l.wav"
done
