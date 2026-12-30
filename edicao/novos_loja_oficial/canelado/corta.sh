cd /tmp/claude-0/s/099323467776/scratchpad/novos/8839; i=0; : > l.txt
while read a d x; do i=$((i+1)); ffmpeg -nostdin -v error -y -threads 2 -ss $a -t $d -i in/A.mov -an -vf "setpts=(PTS-STARTPTS)/1.3,fps=30$x,scale=1080:1920,setsar=1" -c:v libx264 -crf 12 -preset veryfast -pix_fmt yuv420p t$i.mov; echo "file 't$i.mov'" >> l.txt; done <<L
4.7 1.9
10.0 1.5
0.9 1.8
2.9 1.5
11.4 1.9
14.7 1.3
8.0 1.4
16.3 2.6
L
ffmpeg -v error -y -f concat -safe 0 -i l.txt -f lavfi -i anullsrc=r=48000:cl=mono -map 0:v -map 1:a -shortest -c:v libx264 -crf 12 -preset veryfast -pix_fmt yuv420p -c:a pcm_s16le cut0.mov
