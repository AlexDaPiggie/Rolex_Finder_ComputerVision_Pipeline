# joins media/p3/{a,b,c} with the cleaned voice -> previews/scene03.mp4
i=(); for p in a b c; do i+=(-i media/p3/$p/videos/scene3/*/Scene3.mp4); done
ffmpeg -v error -y "${i[@]}" -i ../voice/scene3.m4a -filter_complex "[0:v][1:v][2:v]concat=n=3:v=1[v];[3:a]highpass=f=75,afftdn=nr=10:nf=-52,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,apad[a]" -map "[v]" -map "[a]" -shortest -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart previews/scene03.mp4
