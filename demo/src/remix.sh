#!/usr/bin/env bash
# Mix the narration over the backing track: remix.sh <video in> <music.wav> <voice.wav> <video out>
set -euo pipefail
# Voice: rumble cut, a little warmth and air, gentle compression, a trace of room.
# Music: low, and ducked under speech.
ffmpeg -v error -y -i "$1" -i "$2" -i "$3" -filter_complex "
[2:a]aresample=48000,highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=9000:t=q:w=1:g=2,acompressor=threshold=0.12:ratio=2.2:attack=10:release=150:makeup=1.6,aecho=0.9:0.5:23|37:0.06|0.04,apad=whole_dur=57.2,asplit=2[voice][key];
[1:a]aresample=48000,volume=0.07[bed];[bed][key]sidechaincompress=threshold=0.015:ratio=3:attack=30:release=500[duck];
[voice]aformat=channel_layouts=stereo[vs];[vs][duck]amix=inputs=2:duration=longest:normalize=0,atrim=0:57.2,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -movflags +faststart -t 57.2 "$4"
