"""Decode, count and check each chapter and six geological dates against the stills."""
import sys, subprocess, json, hashlib
from pathlib import Path
from PIL import Image
import numpy as np

def verify(directory,seed):
    source=directory/f'Icefall-Deep-Time-{seed}.mp4'
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(source)]))['streams']
    if len(meta)!=1:raise ValueError('streams')
    s=meta[0]
    if (s['codec_name'],s['width'],s['height'],s['avg_frame_rate'],s['pix_fmt'])!=('h264',1680,1080,'24/1','yuv420p'):
        raise ValueError('encoding')
    pos={8*k:f'{k:03d}' for k in [0,5,31,68,102,120]}
    pos.update({1040+i*72:f'{title}-{az}' for i,(title,az) in enumerate(
        (t,a) for t in ['island','Interior','Lowlands'] for a in [-1,1])})
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',str(source),'-filter_threads','1',
         '-vf','scale=840:540:flags=area','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    n=0;checks={}
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        while True:
            raw=p.stdout.read(840*540*3)
            if not raw:break
            if len(raw)!=840*540*3:raise ValueError('partial frame')
            if n in pos:
                img=Image.open(directory/f'{seed}-{pos[n]}.jpg').convert('RGB').resize((840,540),Image.Resampling.BOX)
                err=abs(np.asarray(img,dtype='f4')-np.frombuffer(raw,'u1').reshape(540,840,3))
                checks[pos[n]]=dict(frame=n,mean=float(err.mean()),p99=float(np.percentile(err,99)))
            n+=1
        if p.wait()!=0:raise ValueError('ffmpeg')
    if n!=1472 or int(s['nb_frames'])!=n or len(checks)!=12:raise ValueError('length')
    if max(row['mean'] for row in checks.values())>=5:raise ValueError(checks)
    out=dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),bytes=source.stat().st_size,
             frames=n,seconds=n/24,checks=checks)
    (directory/f'{seed}-playback.json').write_text(json.dumps(out,indent=1)+'\n')
    print(seed,n,round(max(row['mean'] for row in checks.values()),3),out['sha256'],flush=True)
if __name__=='__main__': verify(Path(sys.argv[1]),int(sys.argv[2]))
