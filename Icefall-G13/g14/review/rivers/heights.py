"""How tall falls are: heights of all falls of 5 m or more, ours and real, on streams of the same steepness.  heights.py OUT.json SPACING RUN:KIND ..."""
import sys,json,os,numpy as np,byslope as B,riverfeat as R
CELL={5:4.615,2:1.846,1:0.,20:18.46}
if __name__=='__main__':
    M=int(sys.argv[2]);res={}
    for a in [f'real:{i}:{CELL[M]}' for i in range(24)]+sys.argv[3:]:
        p=a.split(':');q=R.real(int(p[1]),float(p[2])) if p[0]=='real' else R.ours(os.environ['COAST_WORK']+'/riv/runs/'+p[0]+'/square.npz');res[a]=B.reaches(*q)
    json.dump(res,open(sys.argv[1],'w'))
    E=(-1,.3,.45,.6,.7,.8,.9,1.05,9);T=(5,7,10,15,20,30,50);RE=np.zeros((len(E)-1,1+len(T)))
    def rows(r):
        o=np.zeros((len(E)-1,1+len(T)))
        for L,s,h in r:o[np.searchsorted(E,s)-1]+=[L/1e3]+[sum(x>=t for x in h) for t in T]
        return o
    for k,v in res.items():
        if k.startswith('real'):RE+=rows(v)
    rate=RE[:,1:]/np.maximum(RE[:,:1],1e-9);print('falls at least this tall, m'.ljust(44),''.join(str(t).rjust(14) for t in T))
    print('real, all 24 steep and mountain squares'.ljust(44),''.join(('%d'%x).rjust(14) for x in RE[:,1:].sum(0)))
    for k,v in res.items():
        if not k.startswith('real'):o=rows(v);e=(o[:,:1]*rate).sum(0);print((k+' counted of expected').ljust(44),''.join(('%d of %.1f'%(a,b)).rjust(14) for a,b in zip(o[:,1:].sum(0),e)))
