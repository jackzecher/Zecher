#!/bin/bash
# report_pics.sh OUTFOLDER "KINDS" CORE: our valleys at 20 m and 2 m beside the real square of middling relief, then all three in one picture
W=$COAST_WORK/riv; cd $W/code; o=$1; declare -A R=([steep]=18 [mountain]=10 [lowland]=29) N=([steep]=sm10n [mountain]=mm10n [lowland]=lm10n)
for k in $2; do nice taskset -c $3 $PY look.py $o/p_$k.png m01-0:$k ${N[$k]}:$k real:${R[$k]} > /dev/null && $PY label.py $o/p_$k.png $o/q_$k.png "20 m points, today's rules|2 m points, new rules|Real valley, 1 m survey"; done
[ -f $o/q_steep.png ] && $PY - $o <<'F'
import sys;from PIL import Image
S=sys.argv[1]+'/';I=[Image.open(S+f'q_{k}.png').convert('RGB') for k in('steep','mountain','lowland')];I=[I[0]]+[i.crop((0,56,i.width,i.height)) for i in I[1:]];w=I[0].width;h=sum(i.height for i in I)+20;o=Image.new('RGB',(w,h),'white');y=0
for i in I:o.paste(i,(0,y));y+=i.height+10
o.resize((1800,round(h*1800/w)),Image.LANCZOS).save(S+'rivers.jpg',quality=88);print(o.size)
F
