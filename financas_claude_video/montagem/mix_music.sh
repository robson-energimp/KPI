#!/usr/bin/env bash
# Coloca a trilha por baixo da voz: ~17 dB abaixo, e abaixa sozinha quando há fala (sidechain).
# Uso: ./mix_music.sh <video_sem_musica.mp4> <trilha.wav> <saida.mp4>
set -euo pipefail
ffmpeg -loglevel error -y -i "$1" -i "$2" -filter_complex \
 "[0:a]asplit=2[voz][key];[1:a]volume=-8dB[mus];[mus][key]sidechaincompress=threshold=0.08:ratio=2.5:attack=40:release=700:makeup=1[duck];[voz][duck]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:level=disabled[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -movflags +faststart "$3"
