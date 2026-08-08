#!/bin/zsh

set -euo pipefail

SCRIPT_DIR="${0:A:h}"
PROJECT_DIR="${SCRIPT_DIR:h}"
SOURCE_DIR="$PROJECT_DIR/assets/welcome-loop-audio"
OUTPUT_DIR="$PROJECT_DIR/public/welcome-loop/audio/tracks"

mkdir -p "$OUTPUT_DIR"

source_files=(
  "01-wake-up-now-938.mp3"
  "02-under-gods-grace-918.mp3"
  "03-discover-587.mp3"
  "04-i-believe-in-us-1030.mp3"
  "05-mountains-187.mp3"
  "06-song-of-kindness-524.mp3"
  "07-i-believe-873.mp3"
  "08-classical-vibes-4-684.mp3"
  "09-dreaming-of-you-952.mp3"
)

output_names=(
  "wake-up-now.m4a"
  "under-gods-grace.m4a"
  "discover.m4a"
  "i-believe-in-us.m4a"
  "mountains.m4a"
  "song-of-kindness.m4a"
  "i-believe.m4a"
  "classical-vibes-4.m4a"
  "dreaming-of-you.m4a"
)

titles=(
  "Wake Up Now"
  "Under God's Grace"
  "Discover"
  "I Believe in Us"
  "Mountains"
  "Song of Kindness"
  "I Believe"
  "Classical Vibes 4"
  "Dreaming of You"
)

artists=(
  "Michael Ramir C."
  "Michael Ramir C."
  "Eugenio Mininni"
  "Michael Ramir C."
  "Andrew Ev"
  "Diego Nava"
  "Michael Ramir C."
  "Grigoriy Nuzhny"
  "Michael Ramir C."
)

# Final measured trims keep every selectable track at approximately -18 LUFS.
gain_trims=(-1.8 -0.7 -1.0 -1.3 -2.0 0.1 -0.5 0.0 -0.7)

for index in {1..${#source_files}}; do
  input="$SOURCE_DIR/${source_files[$index]}"
  output="$OUTPUT_DIR/${output_names[$index]}"

  ffmpeg -y -hide_banner -loglevel warning \
    -i "$input" \
    -af "aresample=48000,loudnorm=I=-18:LRA=8:TP=-1.5,volume=${gain_trims[$index]}dB" \
    -c:a aac \
    -b:a 192k \
    -ar 48000 \
    -ac 2 \
    -movflags +faststart \
    -metadata title="${titles[$index]}" \
    -metadata artist="${artists[$index]}" \
    -metadata comment="Licensed Mixkit track for EN2 Worship Night audiovisual use" \
    "$output"

  ffprobe -v error \
    -show_entries format=filename,duration,size \
    -of default=noprint_wrappers=1 \
    "$output"
done
