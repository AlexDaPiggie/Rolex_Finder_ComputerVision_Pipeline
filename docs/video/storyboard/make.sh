# bash make.sh 1  ->  previews/scene01.mp4 (720p, 30 fps, with the cleaned voice)
n=$1; o=$(printf "previews/scene%02d.mp4" $n)
python -m manim -r ${2:-1280,720} --fps ${3:-30} --media_dir media/i --disable_caching scene$n.py Scene$n 2>&1 | grep -E "Error|SCENE|scene$n.py:[0-9]+"
ffmpeg -v error -y -i media/i/videos/scene$n/$(ls -t media/i/videos/scene$n | head -1)/Scene$n.mp4 -i ../voice/scene$n.m4a -filter_complex "[1:a]highpass=f=75,afftdn=nr=10:nf=-52,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,apad[a]" -map 0:v -map "[a]" -shortest -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart $o
