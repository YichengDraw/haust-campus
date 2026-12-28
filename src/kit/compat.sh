#!/bin/bash
set -eu
export CUDA_VISIBLE_DEVICES=3
D=output/delivery/cut/precision
opts=(-c:v av1_nvenc -preset p6 -tune hq -rc vbr -cq 24 -b:v 0 -g 48 -colorspace bt709 -color_primaries bt709 -color_trc bt709)
ROOT=$PWD
cd "$D"
mkdir -p compat
for r in art lab;do
 ffmpeg -nostdin -hide_banner -loglevel error -threads 8 -y -i "$ROOT/tmp/liquid/micro/$r.mp4" -map 0:v:0 -an "${opts[@]}" -g 6 -cq 20 "compat/$r.webm"
 echo "$r done"
done
ffmpeg -nostdin -hide_banner -loglevel warning -threads 12 -y -i master.mp4 -filter_threads 8 -vf scale=1920:960:flags=lanczos+accurate_rnd,format=yuv420p "${opts[@]}" -c:a libopus -b:a 192k -map 0:v:0 -map 0:a:0 -map_chapters 0 -force_key_frames '0,33,60.5,90.75,111,136.25,146.75' compat/film.webm
for f in compat/*.webm;do
 n=$(ffprobe -v error -count_packets -select_streams v:0 -show_entries stream=nb_read_packets -of csv=p=0 "$f")
 if [[ "$f" == *film* ]];then test "$n" = 4092;else test "$n" = 84;fi
 echo "$f" "$n"
done
ls -l compat
