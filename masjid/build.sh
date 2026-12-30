#!/bin/bash
# bash build.sh <video_asal.mp4> <folder_kerja> <output.mp4>
# CHUNKS="0 3" untuk render semula sebahagian overlay sahaja (0-3)
set -e
IN=$1 W=$2 OUT=$3 FPS=25 N=1563 J=4
rm -rf "$W/fr"; mkdir -p "$W"
python3 audio.py "$IN" "$W/mix.wav" &
for j in ${CHUNKS:-0 1 2 3}; do (
  a=$((N*j/J)) b=$((N*(j+1)/J)); d=$W/fr/$j; mkdir -p $d
  node shoot.js $d $a $b $FPS
  ffmpeg -v error -y -framerate $FPS -start_number $a -i $d/%05d.png -vf format=bgra -c:v ffv1 -threads 1 "$W/o$j.mkv"; rm -r $d
) & done; wait
printf "file '%s'\n" "$W"/o{0..3}.mkv > "$W/l.txt"
C=956:1700:62:0
ffmpeg -v error -y -i "$IN" -f concat -safe 0 -i "$W/l.txt" -i "$W/mix.wav" -filter_complex "
[0:v]split=6[a][b][c][d][e][f];
[a]trim=0:9.75,setpts=PTS-STARTPTS,crop=$C,scale=1080:1920,tpad=stop_mode=clone:stop_duration=16.7[A];
[b]trim=9.75:11.14,setpts=PTS-STARTPTS,crop=$C,scale=1080:1920[B];
[c]trim=11.14:12.1,setpts=PTS-STARTPTS,crop=792:1408:200:0,scale=1080:1920[Cc];
[d]trim=12.1:17.16,setpts=PTS-STARTPTS,crop=$C,scale=1080:1920[Dd];
[e]trim=17.16:18.84,setpts=PTS-STARTPTS,crop=792:1408:150:0,scale=1080:1920[E];
[f]trim=18.84:24.48,setpts=PTS-STARTPTS,split[g][h];
[g]trim=0:3.06,setpts=PTS-STARTPTS,crop=$C,scale=1080:1920[G];
[h]trim=3.06:5.64,setpts=(PTS-STARTPTS)*1.36,fps=50,tpad=stop_mode=clone:stop_duration=30[H];
[A][B][Cc][Dd][E][G][H]concat=n=7,setsar=1,fps=50[base];
[base][1:v]overlay=format=auto:eof_action=repeat,format=yuv420p[v]" -map "[v]" -map 2:a -t 62.5 -c:v libx264 -preset veryfast -crf 19 -c:a aac -b:a 192k -movflags +faststart "$OUT"
