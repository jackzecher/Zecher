"""Decompose support of the channel surface into geometry and datum effects.

Use actual native triangles. The control points in the viewer alternate
real routed nodes and curved midpoints. At each chord, compare the same
hydraulic head at three interior fractions on three alternative beds.
"""
import numpy as np
import json, argparse
from pathlib import Path
from scipy.spatial import cKDTree
from numba import njit
from survey import DEMO, WORK, load


def terrain(hd,data):
    f=hd['fields'][0]
    if f['name']!='hgt' or f['enc']!='d16' or f['shape']!=[2560,2560]:
        raise ValueError('unexpected elevation fields')
    b=np.frombuffer(data,'u1',count=2560*2560*2).reshape(2,2560,2560)
    v=b[0].astype('u2')*256+b[1]
    for axis in (0,1):
        np.cumsum(v,axis=axis,dtype='u2',out=v)
    return (hd['z0']+hd['zq']*v.astype('f8')).astype('f4')


def cubic(u):
    return np.stack([-.5*u+u**2-.5*u**3,1-2.5*u**2+1.5*u**3,
                       .5*u+2*u**2-1.5*u**3,-.5*u**2+.5*u**3],axis=-1)


def interpolate(z,points):
    v=points/10.-.5
    k=np.floor(v).astype(np.int32)
    if k.min()<1 or k.max()>=min(z.shape)-2:
        raise ValueError('outside interior')
    c=cubic(v-k)
    result=np.zeros(k.shape[:-1])
    for j in range(4):
        for i in range(4):
            result+=z[k[...,1]+j-1,k[...,0]+i-1]*c[...,1,j]*c[...,0,i]
    return result


@njit(cache=True)
def locate(p, xy, z, tri, off, links, near):
    out=np.full(len(p),np.nan)
    for j in range(len(p)):
        for root in near[j]:
            for t in range(off[root],off[root+1]):
                a,b,c=tri[links[t]]
                dx=xy[b,0]-xy[a,0];dy=xy[b,1]-xy[a,1]
                ex=xy[c,0]-xy[a,0];ey=xy[c,1]-xy[a,1]
                det=dx*ey-dy*ex
                if abs(det)<1.e-12:
                    continue
                x=p[j,0]-xy[a,0];y=p[j,1]-xy[a,1]
                u=(x*ey-y*ex)/det;v=(dx*y-dy*x)/det
                if min(u,v,1-u-v)>=-1.e-9:
                    out[j]=z[a]+u*(z[b]-z[a])+v*(z[c]-z[a])
                    break
            if np.isfinite(out[j]):break
    return out


class LinearTIN:
    def __init__(self,xy,z,tri):
        self.xy,self.z,self.tri=xy,z,tri
        self.index=cKDTree(xy)
        self.off=np.r_[0,np.cumsum(np.bincount(tri.ravel(),minlength=len(xy)))]
        self.links=(np.argsort(tri.ravel(),kind='stable')//3).astype('i4')

    def __call__(self,v):
        points=v.reshape(-1,2)
        near=self.index.query(points,k=min(len(self.xy),5),workers=1)[1]
        out=locate(points,self.xy,self.z,self.tri,self.off,self.links,near)
        if not np.isfinite(out).all():raise ValueError('point not found in native TIN')
        return out.reshape(v.shape[:-1])


def summarize(z,head,design):
    gap=head[:,None]-z
    lateral=gap[:,[0,2]]
    hi=lateral.max(axis=1)
    lo=lateral.min(axis=1)
    vertical=gap[:,1]
    p=lambda v:np.percentile(v,[5,50,95,99]).tolist()
    return dict(n=len(z),one_or_both_below_head_5cm=int((hi>.05).sum()),
        both_below_head_5cm=int((lo>.05).sum()),
        one_or_both_below_design_5cm=int((design-z[:,[0,2]].min(axis=1)>.05).sum()),
        center_below_head_5cm=int((vertical>.05).sum()),
        lower_bank_deficit_m=p(hi),center_deficit_m=p(vertical))


def evaluate(path, seed, folder, html=DEMO):
    hd,body,A=load(html,seed,WORK/'base')
    field=terrain(hd,body)
    del body
    with np.load(path,allow_pickle=False) as state:
        if int(state['seed'])!=seed or state['t']!=0:raise ValueError('wrong state')
        native=LinearTIN(state['xy']-np.array(hd['origin']),state['f_bed'],state['tri'])
        rec=state['l_rec']
        mode=state['l_mode']
        oc=state['l_ocean']
    xy=np.column_stack([A['rx'],A['ry']])
    keys=np.concatenate([np.arange(i,j-1,2) for i,j,_ in hd['rivers']])
    if len(keys)*2!=sum(j-i-1 for i,j,_ in hd['rivers']):raise ValueError('knot order')
    a,mid,b=keys,keys+1,keys+2
    d0,src=native.index.query(xy[a])
    d1,dst=native.index.query(xy[b])
    if max(d0.max(),d1.max())>.005 or not np.array_equal(rec[src],dst):
        raise ValueError('cannot match archive receiver')
    # Exclude pond, ice and terminal transitions for the ordinary-channel contrast.
    ordinary=(mode[src]==0)&(mode[dst]==0)&(oc[src]==0)&(oc[dst]==0)
    report=dict(seed=seed,original_chords=int(len(keys)),ordinary=int(ordinary.sum()),
                max_node_error_m=float(max(d0.max(),d1.max())),quantization_m=hd['zq'],
                percentiles=[5,50,95,99],interior={})
    pt=lambda x:np.percentile(x,[5,50,95,99]).tolist()
    node_delta=interpolate(field,xy[a])-native.z[src]
    report['raster_minus_native_m']=pt(node_delta[ordinary])
    report['midpoint_deflection_m']=pt(np.linalg.norm(xy[mid]-.5*(xy[a]+xy[b]),axis=1)[ordinary])
    data={}
    for t in (.25,.5,.75):
        # Straight physical receiver chord vs the two-segment export polyline.
        i=keys+int(t>=.5)
        u=t*2-int(t>=.5)
        def lerp(k):
            return A[k][i]*(1-u)+A[k][i+1]*u
        def banks(j,k,z):
            direction=k-j
            n=np.stack([-direction[:,1],direction[:,0]],axis=1)
            n/=np.linalg.norm(n,axis=1)[:,None]
            center=j*(1-z)+k*z
            return center[:,None,:]+n[:,None,:]*lerp('rw')[:,None,None]*np.array([-1,0,1])[None,:,None]
        straight=banks(native.xy[src],native.xy[dst],t)
        curved=banks(xy[i],xy[i+1],u)
        h=lerp('rz')
        nominal=h+lerp('rbank')-lerp('rmean')
        zstraight=native(straight)
        edge=(1-t)*native.z[src]+t*native.z[dst]
        if np.max(np.abs(zstraight[:,1]-edge))>1.e-7:
            raise ArithmeticError('receiver interpolation error')
        zcurve=native(curved)
        zsmooth=interpolate(field,curved)
        cursor=(1-u)*A['ctlOffset'][i]+u*A['ctlOffset'][i+1]
        rise=np.interp(cursor,np.arange(len(A['ctlRise'])),A['ctlRise'])
        group=dict(native_chord=zstraight,native_curved=zcurve,raster_curved=zsmooth)
        results={k:summarize(z[ordinary],h[ordinary],nominal[ordinary]) for k,z in group.items()}
        results['raster_curved_raised']=summarize(zsmooth[ordinary],(h+rise)[ordinary],nominal[ordinary])
        results['all_raster_curved_raised']=summarize(zsmooth,h+rise,nominal)
        report['interior'][str(t)]=results
        data[str(t)]=np.c_[a,src,dst,ordinary,curved[:,1],h,rise,nominal,zstraight,zcurve,zsmooth,A['rq'][a]]
    columns='first_knot source receiver ordinary x y datum rise design '
    columns+=' '.join(x+'_'+k for x in ['native','curved','raster'] for k in ['R','C','L'])+' discharge'
    np.savez_compressed(folder/f'{seed}-support.npz',columns=columns,**data)
    (folder/f'{seed}-support.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(seed,report['ordinary'],report['raster_minus_native_m'],flush=True)
    for k,stats in report['interior'].items():
        print(k,{v:q['one_or_both_below_head_5cm'] for v,q in stats.items()},flush=True)


def unit():
    xy=np.array([[0.,0.],[40.,0.],[0.,40.],[40.,40.]])
    plane=lambda p:7.-.25*p[...,0]+.5*p[...,1]
    tin=LinearTIN(xy,plane(xy),np.array([[0,1,2],[2,1,3]]))
    test=np.random.default_rng(17).uniform(0.,40.,(100,3,2))
    np.testing.assert_allclose(tin(test),plane(test),rtol=0.,atol=1.e-11)
    np.testing.assert_allclose(tin(xy),plane(xy),rtol=0.,atol=1.e-11)
    z=plane(np.indices((15,15))[::-1].transpose(1,2,0)*10.+5.)
    np.testing.assert_allclose(interpolate(z,test+25.),plane(test+25.),rtol=0.,atol=1.e-11)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('states',type=Path)
    parser.add_argument('--html',default=DEMO,type=Path)
    parser.add_argument('--out',default=WORK/'support',type=Path)
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    unit()
    for seed in (281115,321492):
        evaluate(args.states/str(seed)/'stage6.npz',seed,args.out,args.html)
