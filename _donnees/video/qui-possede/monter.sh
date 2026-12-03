#!/bin/sh
# monter.sh <indice> <nom-fichier> : images -> muette -> film sonorisé, version Discord, couverture
set -e
i=$1; n=$2
[ "$(ls img$i | wc -l)" = 450 ] || { echo "images manquantes pour $i"; exit 1; }
ffmpeg -v error -y -framerate 30 -i img$i/f_%04d.jpg -c:v libx264 -crf 23 -preset medium -pix_fmt yuv420p -movflags +faststart tmp-$i.mp4 && mv tmp-$i.mp4 $n-muette.mp4
ffmpeg -v error -y -i $n-muette.mp4 -i son1-norm.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -shortest -movflags +faststart tmp-$i.mp4 && mv tmp-$i.mp4 $n.mp4
ffmpeg -v error -y -i $n.mp4 -vf scale=720:1280 -c:v libx264 -crf 24 -preset medium -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart tmp-$i.mp4 && mv tmp-$i.mp4 $n-discord.mp4
cp img$i/f_0040.jpg $n-couverture.jpg
ls -la $n*.mp4 | awk '{print $5, $9}'
