"""The whole island from its 54 squares of finer points: heights every 10 m, then counted on 30 m cells like the real islands.  mosaic.py START.npz OUT.json SQUARE.npz [...]   (KEEP=file.npz also saves the 10 m heights, GRID=file.npz the 30 m cells for gentle.py and islpic.py)
Ground outside the squares is sea and comes from START. Squares were run in separate parts, so neighbours can differ along their common edge: the step is measured and printed.
EVEN=300 spreads each step over 300 m on both sides before the count on 30 m cells, so that an edge is not counted as a cliff. The 10 m heights are saved as they are. mosaic.py test checks it."""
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
def even(z,S,w):
    """Half of the step between two squares to each side, fading out over w cells. Only where both sides are land; fine shapes stay as they are."""
    from scipy import ndimage as ndi
    o=z.copy();at={(int(a[0]),int(a[1])):(a,b) for _,_,a,b in S}
    for ax in(0,1):
        for a,b in at.values():
            n=at.get((int(b[0]),int(a[1])) if ax==0 else (int(a[0]),int(b[1])))
            if n is None:continue
            T=o if ax==0 else o.T;p=b[ax];r=np.s_[a[1-ax]:b[1-ax]];l,h=T[r,p-1],T[r,p];k=(l>0)&(h>0)
            if k.sum()<5:continue
            st=ndi.gaussian_filter1d(np.where(k,h-l,0.),3)/np.maximum(ndi.gaussian_filter1d(k.astype(float),3),.2);d=(np.arange(w)+.5)/w;f=(1-d)[None]*st[:,None]/2
            for q,g in((np.s_[p-w:p],f[:,::-1]),(np.s_[p:p+w],-f)):v=T[r,q];v[:]=np.where(v>0,np.maximum(v+g,.3),v)
    return o
def test():
    n=400;y,x=np.indices((n,n))*1.;z=5000-.1*x+.2*y;z[:,200:]+=20;z[200:]-=8;S=[(None,1.,np.array([i,j]),np.array([i+200,j+200])) for i in(0,200) for j in(0,200)];a=seams(z,S)[0];e=even(z,S,30);b=seams(e,S)[0];far=np.abs(e-z)[60:140,60:140].max();g=np.abs(np.diff(e,axis=1)).max();ok=a[0]>7 and b[2]<1.5 and far==0 and g<1.;print('pass' if ok else 'FAIL',f'steps of 20 and 8 m, half / 9 in 10 / 99 in 100: before {a}, after {b}; change far from edges {far}; largest step between neighbours {g:.2f} m');sys.exit(0 if ok else 1)
if __name__=='__main__':
    if sys.argv[1]=='test':test()
    z,k,lo=base(sys.argv[1]);S=[put(z,k,lo,f) for f in sys.argv[3:]];print(len(S),'squares, covered %.3f at least'%min([s[1] for s in S],default=1));e=seams(z,S) if S else None;print('step across shared edges, m, half / 9 in 10 / 99 in 100:',e and e[0],'inside the squares:',e and e[1])
    if os.environ.get('KEEP'):np.savez_compressed(os.environ['KEEP'],z=z[::-1].astype('f4'),k=k[::-1]>=.5,lo=lo)
    w=int(float(os.environ.get('EVEN','0'))/10)
    if w:z=even(z,S,w);e=seams(z,S);print(f'evened out over {w*10} m, step across shared edges then:',e[0])
    C=whole.cells(z[::-1],k[::-1])
    if os.environ.get('GRID'):np.savez_compressed(os.environ['GRID'],z=C[0],l=C[1],k=C[2],s=C[3])
    import more;r={**whole.measure(*C),**more.measure(*C)};json.dump(r,open(sys.argv[2],'w'),indent=1,default=float);print({q:r[q] for q in('land_km2','top_m','shore_km','peaks_150','lakes_1ha','islets')})
