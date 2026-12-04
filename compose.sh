#!/bin/zsh
# compose.sh <swap.mp4> <outprefix>  -> <outprefix>_16x9.mp4, <outprefix>_meme.mp4
set -e
cd ${0:A:h}
SW=$1; O=$2
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 src/walkout.mp4)
XF=27.75; END=$(( D + 0.6 ))
# 16:9: swap video upscaled, end card dissolves in at XF, holds to END; original audio, fade out
ffmpeg -v error -y -i $SW -loop 1 -t $(( END - XF )) -i work/endcard.png -i work/audio_clean.m4a -filter_complex "
 [0:v]fps=24000/1001,scale=1920:1080:flags=lanczos,setsar=1,tpad=stop_mode=clone:stop_duration=3,trim=0:$END,setpts=PTS-STARTPTS,format=yuv420p[v];
 [1:v]scale=3840:2160,zoompan=z='1+0.0008*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=24000/1001,format=yuv420p,setsar=1[e];
 [v]trim=0:$(( XF + 0.6 )),setpts=PTS-STARTPTS[vt];
 [vt][e]xfade=transition=fade:duration=0.6:offset=${XF}[vo];
 [2:a]apad,atrim=0:$END,afade=out:st=$(( END - 1.8 )):d=1.8[ao]" \
 -map "[vo]" -map "[ao]" -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart ${O}_16x9.mp4
# meme frame: caption bar on top, video below
ffmpeg -v error -y -i ${O}_16x9.mp4 -i work/meme_bg.png -filter_complex "
 [0:v]scale=1080:608:flags=lanczos[v];[1:v]loop=-1:1,fps=24000/1001[bg];[bg][v]overlay=0:250:shortest=1,format=yuv420p" \
 -map 0:a -c:v libx264 -crf 18 -preset slow -c:a copy -movflags +faststart ${O}_meme.mp4
ls -la ${O}_*.mp4
