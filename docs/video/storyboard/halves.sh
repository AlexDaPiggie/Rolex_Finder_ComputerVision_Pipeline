# ONLY_B=1 before the command keeps the first half and renders only the second
# bash halves.sh SCENE SPLIT [W,H] [FPS]  ->  previews/sceneNN.mp4, rendered as two halves at the same time (split = animation number)
n=$1; s=$2; o=$(printf "previews/scene%02d.mp4" $n); d=media/p$n
[ -n "$ONLY_B" ] && rm -rf $d/b || rm -rf $d
r(){ python -m manim -r $1 --fps $2 -n $4 --media_dir $d/$3 --disable_caching scene$n.py Scene$n 2>&1 | tee $d.$3.log | grep -E "Error|SCENE|scene$n.py:[0-9]+"; }
[ -n "$ONLY_B" ] || r ${3:-1280,720} ${4:-30} a 0,$s & r ${3:-1280,720} ${4:-30} b $s,999 & wait
# both halves draw the animation at the split, so the first one is cut where the second one starts
len(){ ffprobe -v error -show_entries stream=duration -of csv=p=0 $d/$1/videos/scene$n/*/Scene$n.mp4 | tr -d '\r'; }
full=$(grep -oE "SCENE $n: [0-9.]+" $d.b.log | awk '{print $3}'); cut=$(awk "BEGIN{print $full-$(len b)}")
ffmpeg -v error -y -i $d/a/videos/scene$n/*/Scene$n.mp4 -i $d/b/videos/scene$n/*/Scene$n.mp4 -i ../voice/scene$n.m4a -filter_complex "[0:v]trim=end=$cut,setpts=PTS-STARTPTS[c];[c][1:v]concat=n=2:v=1[v];[2:a]highpass=f=75,afftdn=nr=10:nf=-52,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,apad[a]" -map "[v]" -map "[a]" -shortest -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart $o
ffprobe -v error -show_entries stream=codec_type,duration -of csv=p=0 $o
