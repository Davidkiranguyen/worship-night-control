#!/bin/zsh

set -euo pipefail

SCRIPT_DIR="${0:A:h}"
PROJECT_DIR="${SCRIPT_DIR:h}"
SOURCE_DIR="$PROJECT_DIR/assets/welcome-loop-audio"
OUTPUT_DIR="$PROJECT_DIR/public/welcome-loop/audio"
OUTPUT_FILE="$OUTPUT_DIR/EN2_Worship_Night_Welcome_Suite.m4a"

mkdir -p "$OUTPUT_DIR"

ffmpeg -y -hide_banner -loglevel warning \
  -i "$SOURCE_DIR/01-wake-up-now-938.mp3" \
  -i "$SOURCE_DIR/02-under-gods-grace-918.mp3" \
  -i "$SOURCE_DIR/03-discover-587.mp3" \
  -i "$SOURCE_DIR/04-i-believe-in-us-1030.mp3" \
  -i "$SOURCE_DIR/05-mountains-187.mp3" \
  -i "$SOURCE_DIR/01-wake-up-now-938.mp3" \
  -filter_complex \
  "[0:a]aresample=48000,asetpts=N/SR/TB[a0];
   [1:a]aresample=48000,asetpts=N/SR/TB[a1];
   [2:a]aresample=48000,asetpts=N/SR/TB[a2];
   [3:a]aresample=48000,asetpts=N/SR/TB[a3];
   [4:a]aresample=48000,asetpts=N/SR/TB[a4];
   [5:a]aresample=48000,asetpts=N/SR/TB[a5];
   [a0][a1]acrossfade=d=5:c1=tri:c2=tri[x1];
   [x1][a2]acrossfade=d=5:c1=tri:c2=tri[x2];
   [x2][a3]acrossfade=d=5:c1=tri:c2=tri[x3];
   [x3][a4]acrossfade=d=5:c1=tri:c2=tri[x4];
   [x4][a5]acrossfade=d=5:c1=tri:c2=tri[x5];
   [x5]atrim=start=5:end=760.842,asetpts=PTS-STARTPTS,
   loudnorm=I=-18:LRA=8:TP=-1.5,
   volume=-1.6dB[aout]" \
  -map "[aout]" \
  -c:a aac \
  -b:a 192k \
  -ar 48000 \
  -ac 2 \
  -movflags +faststart \
  -metadata title="EN2 Worship Night Welcome Suite" \
  -metadata artist="Mixkit artists · curated for EN2 Worship Night" \
  -metadata comment="5-track licensed audiovisual suite · see WELCOME_LOOP_ASSETS.md" \
  "$OUTPUT_FILE"

ffprobe -v error \
  -show_entries format=duration,size,bit_rate:format_tags=title,artist,comment \
  -of default=noprint_wrappers=1 \
  "$OUTPUT_FILE"
