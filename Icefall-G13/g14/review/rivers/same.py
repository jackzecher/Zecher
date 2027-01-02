"""Are two runs the same to the last bit? And what did the river rules do?"""
import numpy as np,os,json,sys
S=os.environ['COAST_WORK']+'/riv/runs/'
if sys.argv[1]=='notes':
    for r in sys.argv[2:]:print(r,[(round(t),{k:(round(v,1) if isinstance(v,float) else v) for k,v in e.items()}) for t,e in json.load(open(S+r+'/report.json'))['river_notes']])
else:
    a,b=np.load(S+sys.argv[1]+'/square.npz'),np.load(S+sys.argv[2]+'/square.npz');bad=[k for k in b.files if k not in a.files or not np.array_equal(a[k],b[k],equal_nan=b[k].dtype.kind=='f')];print(sys.argv[1],'and',sys.argv[2],'identical in',len(b.files)-len(bad),'of',len(b.files),'fields',bad[:5])
