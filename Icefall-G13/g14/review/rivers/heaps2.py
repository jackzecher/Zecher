"""Loose ground in one finished run: the thickest, the volume, and how much of the square lies under more than 50 m of it.  heaps2.py RUN [...]"""
import sys,os,glob,json,numpy as np
S=os.environ['COAST_WORK']+'/riv/runs/'
for r in sys.argv[1:]:
    for f in sorted(glob.glob(S+r+'/square*.npz')):
        a=np.load(f);b=a['box'];k=(a['xy'][:,0]>=b[0])&(a['xy'][:,0]<b[2])&(a['xy'][:,1]>=b[1])&(a['xy'][:,1]<b[3]);s=a['f_sed'][k];A=a['area'][k];land=a['ocean'][k]==0;s=s*land;print(r,os.path.basename(f)[:-4],'thickest %.1f m, %.1f million m3, over 50 m on %.2f ha'%(s.max(),(s*A).sum()/1e6,A[s>50].sum()/1e4),'| slides cut short',sum(n[1].get('slides_cut_short',0) for n in json.loads(open(S+r+'/report.json').read()).get('river_notes',[])))
