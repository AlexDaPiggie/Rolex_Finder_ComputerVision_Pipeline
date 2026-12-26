# bash sheet.sh SCENE T1 T2 ...  ->  media/sheet.png, frames of the preview at these seconds, 3 per row
n=$(printf "previews/scene%02d.mp4" $1); shift; rm -f media/sh_*.png; i=0
for t in "$@"; do ffmpeg -v error -y -ss $t -i $n -frames:v 1 -vf scale=640:-1 media/sh_$(printf %02d $i).png & i=$((i+1)); done; wait
ffmpeg -v error -y -i media/sh_%02d.png -vf "tile=3x$(((i+2)/3)):padding=6" -frames:v 1 media/sheet.png
