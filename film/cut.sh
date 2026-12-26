# joins shots, titles and score into the 30 s film: 900 frames at 30 per second
S=$1; O=$2; V=$S/cut; rm -rf $V; mkdir -p $V; i=0
put(){ d=$1; a=$2; n=$3; for ((k=a;k<a+n;k++)); do f=$d/$(printf %04d $k).jpg; [ -f $f ] || { echo missing $f; exit 1; }; ln -s $f $V/$(printf %04d $i).jpg; i=$((i+1)); done; }
F=$S/film; put $F/q 0 125; put $F/f 2 75; put $S/ttl/map 0 85; put $F/h 10 60; put $F/l 10 65; put $F/i 16 105; put $F/u 0 120; for m in m1 m2 m3 m4; do put $F/$m 0 35; done; put $F/d 0 125; echo frames $i
python3 music.py $S/score.wav 30 16.2 21.1667 25.8333
python3 burn.py $S | ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -framerate 30 -i - -i $S/score.wav -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -t 30 -c:v libx264 -preset fast -crf 18 -maxrate 14M -bufsize 20M -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 192k -movflags +faststart $O
