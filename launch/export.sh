#!/bin/bash
set -eu
mkdir -p tmp/film output
for cut in portrait wide; do
  f="output/He-Who-Smelt-It-$cut.mp4"
  ffmpeg -v error -y -i "tmp/film/$cut.mp4" -i tmp/film/music.wav -c:v copy -c:a aac -b:a 256k -ar 48000 -af volume=-0.6dB -metadata title="He Who Smelt It" -movflags +faststart "$f"
  ffmpeg -v error -y -i "$f" -vf "select='eq(n,42)+eq(n,101)+eq(n,217)+eq(n,345)+eq(n,446)+eq(n,517)+eq(n,644)+eq(n,741)+eq(n,878)',scale=460:-2,tile=3x3" -frames:v 1 -q:v 2 "tmp/film/check-$cut.jpg"
  ffprobe -v error -show_entries stream=codec_name,width,height,duration,nb_frames,channels,avg_frame_rate "$f"
done
