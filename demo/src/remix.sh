#!/usr/bin/env bash
# Remix the narration over the backing track: remix.sh <video in> <music.wav> <narr dir> <video out>
set -euo pipefail
in=$1 music=$2 narr=$3 out=$4
clips=(problem:500 intro:9500 call:15900 stack:24100 board:38300 dispatch:44400 close:51600)
args=(-i "$in" -i "$music"); graph=""; mix=""; n=2
for c in "${clips[@]}"; do
  args+=(-i "$narr/${c%%:*}.wav")
  graph+="[$n:a]aresample=48000,adelay=${c##*:}:all=1[v$n];"; mix+="[v$n]"; n=$((n+1))
done
# Voice: rumble cut, presence lift, gentle compression. Music: low, and ducked under speech.
graph+="${mix}amix=inputs=${#clips[@]}:duration=longest:normalize=0,highpass=f=80,equalizer=f=3000:t=q:w=1:g=3,acompressor=threshold=0.1:ratio=3:attack=5:release=80:makeup=2,apad=whole_dur=57.2,asplit=2[voice][key];"
graph+="[1:a]aresample=48000,volume=0.14[bed];[bed][key]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=400[duck];"
graph+="[voice]aformat=channel_layouts=stereo[vs];[vs][duck]amix=inputs=2:duration=longest:normalize=0,atrim=0:57.2,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]"
ffmpeg -v error -y "${args[@]}" -filter_complex "$graph" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -movflags +faststart -t 57.2 "$out"
