# bash parts11.sh 14 27 43 [W,H] [FPS] : scene 11 in four parts, two at a time, joined with the voice -> previews/scene11.mp4
z=${4:-1280,720}; f=${5:-30}; d=media/p11; n=11
# JOIN=1 before the command only joins the parts that are there
[ -n "$JOIN" ] || { rm -rf $d; mkdir -p $d; }
r(){ python -m manim -r $z --fps $f -n $2 --media_dir $d/$1 --disable_caching scene$n.py Scene$n > $d/$1.log 2>&1; }
[ -n "$JOIN" ] || { r a 0,$1 & r b $(($1+1)),$2 & wait; r c $(($2+1)),$3 & r d $(($3+1)),999 & wait; }
i=""; k=0; flt=""; prev=0; m=0
declare -a S E
for p in a b c d; do
  v=$(ls $d/$p/videos/scene$n/*/Scene$n.mp4); l=$(ffprobe -v error -show_entries stream=duration -of csv=p=0 "$v" | tr -d '\r')
  E[$k]=$(grep -oE "SCENE $n: [0-9.]+" $d/$p.log | awk '{print $3}'); S[$k]=$(awk "BEGIN{print ${E[$k]}-$l}"); echo "$p ${S[$k]} to ${E[$k]} $(grep -oE 'late.*' $d/$p.log)"; i="$i -i $v"; k=$((k+1))
done
for k in 0 1 2 3; do
  if [ $k -lt 3 ]; then awk "BEGIN{exit !(${S[$((k+1))]}>${E[$k]}+0.02)}" && echo "pause after part $k filled with its last frame (fine only if that part ends on a wait)"; t="tpad=stop_mode=clone:stop_duration=3,trim=end=$(awk "BEGIN{print ${S[$((k+1))]}-${S[$k]}}"),"; else t=""; fi
  flt="$flt[$k:v]${t}setpts=PTS-STARTPTS[v$k];"
done
ffmpeg -v error -y $i -i ../voice/scene$n.m4a -filter_complex "$flt[v0][v1][v2][v3]concat=n=4:v=1[v];[4:a]highpass=f=75,afftdn=nr=10:nf=-52,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,apad[a]" -map "[v]" -map "[a]" -shortest -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart previews/scene11.mp4
ffprobe -v error -show_entries stream=codec_type,duration -of csv=p=0 previews/scene11.mp4; echo END
