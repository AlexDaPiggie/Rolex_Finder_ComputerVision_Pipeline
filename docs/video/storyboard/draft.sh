# bash draft.sh SCENE SPLIT T1 T2 ...  ->  media/draft.png, quick 640x360 check of the layout at these seconds, 4 per row
n=$1; s=$2; shift 2; d=media/d$n; rm -rf $d
r(){ python -m manim -r 640,360 --fps 6 -n $2 --media_dir $d/$1 --disable_caching scene$n.py Scene$n > $d.$1.log 2>&1; grep -E "Error|SCENE|scene$n.py:[0-9]+" $d.$1.log; }
r a 0,$s & r b $((s+1)),999 & wait
len(){ ffprobe -v error -show_entries stream=duration -of csv=p=0 $d/$1/videos/scene$n/*/Scene$n.mp4 | tr -d '\r'; }
grep -q 'SCENE' $d.b.log || exit 1
full=$(grep -oE "SCENE $n: [0-9.]+" $d.b.log | awk '{print $3}'); cut=$(awk "BEGIN{print $full-$(len b)}"); echo "split at $cut s"
i=0; rm -f media/dr_*.png
for t in "$@"; do
  if awk "BEGIN{exit !($t<$cut)}"; then p=a; q=$t; else p=b; q=$(awk "BEGIN{print $t-$cut}"); fi
  ffmpeg -v error -y -ss $q -i $d/$p/videos/scene$n/*/Scene$n.mp4 -frames:v 1 media/dr_$(printf %02d $i).png; i=$((i+1))
done
ffmpeg -v error -y -i media/dr_%02d.png -vf "tile=4x$(((i+3)/4)):padding=6" -frames:v 1 media/draft.png
