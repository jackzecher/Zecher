"""The whole island from its 54 squares of finer points: heights every 10 m, then counted on 30 m cells like the real islands.  mosaic.py START.npz OUT.json SQUARE.npz [...]   (KEEP=file.npz also saves the 10 m heights, GRID=file.npz the 30 m cells for gentle.py and islpic.py)
Ground outside the squares is sea and comes from START. Squares were run in separate parts, so neighbours can differ a little along their common edge: the step is measured and printed."""
import sys,json,os,numpy as np
import whole,feat
def level(b,w,oc,mode):lk=(mode==2)&~oc&(w-b>.08);s=np.where(lk,w,b);return np.where(oc,np.minimum(b,-.5),np.maximum(s,.3)),lk
def base(f):
    a=np.load(f);xy,T=a['xy'],a['tri'].astype(np.int64);oc=a['l_ocean']==1;s,lk=level(a['f_bed'].astype(float),a['l_w'].astype(float),oc,a['l_mode']);lo=xy.min(0);n=int(np.ptp(xy,0).max()//30)*3;x,y=(xy-lo).T/10.
    return np.nan_to_num(feat.paint(x,y,T,s,n),nan=-50.),np.nan_to_num(feat.paint(x,y,T,lk.astype(float),n)),lo
def put(z,k,lo,f):
    """Lay one square over the picture. Cells whose centre lies inside the square only."""
    a=np.load(f);b=a['box'];oc=a['ocean']==1;s,lk=level(a['f_bed'].astype(float),a['w'].astype(float),oc,a['mode']);i0=np.ceil((b[:2]-lo)/10-1e-6).astype(int);i1=np.ceil((b[2:]-lo)/10-1e-6).astype(int);n=int((i1-i0).max())+2;o=i0-1;x,y=(a['xy']-lo).T/10.-o[:,None];T=a['tri'].astype(np.int64)
    u,v=feat.paint(x,y,T,s,n),feat.paint(x,y,T,lk.astype(float),n);m=i1-i0;w=u[1:1+m[1],1:1+m[0]];q=np.nan_to_num(v[1:1+m[1],1:1+m[0]]);g=np.isfinite(w);at=np.s_[i0[1]:i1[1],i0[0]:i1[0]];z[at]=np.where(g,w,z[at]);k[at]=np.where(g,q,k[at]);return b,float(g.mean()),i0,i1
def seams(z,S):
    """Median and 9 in 10 of the step across edges that two squares share, beside the step between neighbouring cells inside them."""
    e=[];i=[]
    for _,_,a,b in S:
        for c,d,_,_ in(()):pass
        for ax in(0,1):
            p=b[ax]-1;q=np.s_[a[1]:b[1],p:p+2] if ax==0 else np.s_[p:p+2,a[0]:b[0]];r=np.s_[a[1]:b[1],p-41:p-39] if ax==0 else np.s_[p-41:p-39,a[0]:b[0]]
            for w,o in((q,e),(r,i)):
                v=z[w]
                if v.shape[1-ax if ax==0 else 0]<2:continue
                l=(v>0).all(1 if ax==0 else 0);o.append(np.abs(np.diff(v,axis=1 if ax==0 else 0)).ravel()[l])
    f=lambda o:tuple(np.round(np.percentile(np.concatenate(o),[50,90,99]),2));return f(e),f(i)
if __name__=='__main__':
    z,k,lo=base(sys.argv[1]);S=[put(z,k,lo,f) for f in sys.argv[3:]];print(len(S),'squares, covered %.3f at least'%min([s[1] for s in S],default=1));e=seams(z,S) if S else None;print('step across shared edges, m, half / 9 in 10 / 99 in 100:',e and e[0],'inside the squares:',e and e[1])
    if os.environ.get('KEEP'):np.savez_compressed(os.environ['KEEP'],z=z[::-1].astype('f4'),k=k[::-1]>=.5,lo=lo)
    C=whole.cells(z[::-1],k[::-1])
    if os.environ.get('GRID'):np.savez_compressed(os.environ['GRID'],z=C[0],l=C[1],k=C[2],s=C[3])
    r=whole.measure(*C);json.dump(r,open(sys.argv[2],'w'),indent=1,default=float);print({q:r[q] for q in('land_km2','top_m','shore_km','peaks_150','lakes_1ha','islets')})
