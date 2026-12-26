# bash join.sh  ->  previews/full.mp4 (voice + music) and previews/full_voice.mp4 (no music); run sound.py and music.py first
set -e
d=media/sound; : > $d/v.txt; : > $d/a.txt
for n in $(seq -w 0 12); do echo "file '../../previews/scene$n.mp4'" >> $d/v.txt; echo "file 'scene$n.wav'" >> $d/a.txt; done
f(){ ffmpeg -v error -y "$@"; }
f -f concat -safe 0 -i $d/v.txt -map 0:v -c copy $d/video.mp4 &
f -f concat -safe 0 -i $d/a.txt -c copy $d/voice.wav & wait
# the music sits about 20 dB under the voice and gives way a little more while the voice talks
I=$(ffmpeg -hide_banner -nostats -i $d/music.wav -af ebur128 -f null - 2>&1 | grep -E '^ +I:' | tail -1 | awk '{print $2}')
g=$(awk "BEGIN{print ${MUSIC:--28}-($I)}")
f -i $d/voice.wav -i $d/music.wav -filter_complex "[0:a]pan=stereo|c0=c0|c1=c0,asplit=2[v][k];[1:a]volume=${g}dB,equalizer=f=1800:t=q:w=0.8:g=-4[m];[m][k]sidechaincompress=threshold=0.03:ratio=2:attack=150:release=900,asplit=2[b][bed];[v][b]amix=inputs=2:normalize=0:duration=first,aresample=192000,alimiter=limit=-1.5dB:level=0,aresample=48000[a]" -map "[a]" -c:a pcm_f32le $d/mix.wav -map "[bed]" -c:a pcm_f32le $d/bed.wav
f -i $d/video.mp4 -i $d/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -movflags +faststart previews/full.mp4 &
f -i $d/video.mp4 -i $d/voice.wav -map 0:v -map 1:a -c:v copy -af "pan=stereo|c0=c0|c1=c0" -c:a aac -b:a 256k -movflags +faststart previews/full_voice.mp4 & wait
