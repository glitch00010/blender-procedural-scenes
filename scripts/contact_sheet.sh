#!/usr/bin/env bash
# Make one image out of several frames of a video, so a whole animation can be
# reviewed with a single look.
#
#   contact_sheet.sh video.mp4 [out.png] [count=6] [columns=3] [width=480]
#   contact_sheet.sh video.mp4 --gif out.gif [width=640] [fps=12]   # preview GIF for a README
set -euo pipefail
video="${1:?usage: contact_sheet.sh video.mp4 [out.png] [count] [cols] [width]}"

if [[ "${2:-}" == "--gif" ]]; then
  out="${3:?gif output path}"; w="${4:-640}"; fps="${5:-12}"
  ffmpeg -v error -y -i "$video" \
    -vf "fps=$fps,scale=$w:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer" \
    "$out"
  echo "$out"; exit 0
fi

out="${2:-${video%.*}_sheet.png}"; count="${3:-6}"; cols="${4:-3}"; w="${5:-480}"
frames=$(ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=nb_read_packets -of csv=p=0 "$video")
rows=$(( (count + cols - 1) / cols ))
sel=""
for i in $(seq 0 $((count - 1))); do
  n=$(( i * (frames - 1) / (count - 1) ))
  sel+="eq(n\\,$n)+"
done
ffmpeg -v error -y -i "$video" -vf "select='${sel%+}',scale=$w:-1,tile=${cols}x${rows}" -frames:v 1 -fps_mode vfr "$out"
echo "$out ($count of $frames frames)"
