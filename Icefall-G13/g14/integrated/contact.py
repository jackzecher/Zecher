"""I5. Evaluate rock under the overburden. Work on disposable builds only."""
from pathlib import Path
import argparse,ast,json,sys
import coastal,trial,grow
from audit import SEEDS,digest,write
import numpy as np

OLD="K,coh,cover=s.geo.rock(s.g,f['bed'],f['cum'])"
NEW="K,coh,cover=s.geo.rock(s.g,f['bed']-f['sed'],f['cum'])"

def prepare(w,out):
    if out.exists():raise FileExistsError(out)
    coastal.prepare(w,out,'I4')
    src=out/'build/engine/form.py'
    before=digest(src)
    if before!=digest(w/'head/build/engine/form.py'):raise ValueError('I4 engine mismatch')
    body=src.read_text()
    if body.count(OLD)!=1 or NEW in body:raise ValueError('ambiguous rock calls')
    src.write_text(body.replace(OLD,NEW))
    if src.read_text().replace(NEW,OLD)!=body:raise ArithmeticError('nonlocal change')
    write(out/'contact.json',dict(label='I5',original=before,form=digest(src),
             treatment=digest(out/'treatment.json'),code=digest(Path(__file__))))
    print('I5',before,digest(src),flush=True)

def identify(w):
    record=json.loads((w/'contact.json').read_text())
    target=w/'build/engine/form.py'
    item=w/'treatment.json'
    if (record['form']!=digest(target) or record['code']!=digest(Path(__file__)) or
        record['treatment']!=digest(item)):raise ValueError('I5 build')
    info=json.loads(item.read_text())
    for name,sha in info['code'].items():
        if digest(Path(__file__).parent/name)!=sha:raise ValueError(name)
    if info['pressure']!='hydraulic' or info['label']!='I4':raise ValueError('treatment')
    expr=[n for n in ast.walk(ast.parse(target.read_text())) if isinstance(n,ast.Call)
            and isinstance(n.func,ast.Attribute) and n.func.attr=='rock']
    if len(expr)!=1 or ast.unparse(expr[0])!="s.geo.rock(s.g, f['bed'] - f['sed'], f['cum'])":
        raise ValueError('lookup expression')
    return record

def run(w,s,start,through):
    identify(w)
    coastal.Observer.mobile=True
    coastal.Observer.mode='hydraulic'
    trial.Recorder=coastal.Observer
    if not 0<=start<through<=6:raise ValueError('stages')
    grow.grow(w,s,'primary' if not start else f'replay-{start}',through=through,
        restart=f'primary:{start}' if start else None,model='I5',observer=trial.attach)

def expose(geo,coords,elevation,uptake):
    g=dict(coords)
    k,c,cover=geo.rock(g,elevation,uptake)
    # Match the exact subtraction order in world.rock.
    h=(elevation-uptake)-(g['zu']+g['warp'])
    unit=np.searchsorted([0.,70.,165.,330.],h,side='right')
    if not np.array_equal(unit!=0,cover):raise ArithmeticError('contact class')
    if min(k.min(),c.min(),g['rms'].min())<=0.:raise ArithmeticError('nonpositive')
    return unit,np.stack([k,c,g['rms']])

def test(geo):
    arr=np.arange(1,81,dtype=float)
    xy=np.stack((12000+31*arr,17005-17*arr),axis=1)
    g=geo.at(xy)
    g['zu']=np.full(80,-1000.)
    g['warp']=np.zeros(80)
    stock=arr*2.
    b=np.tile(np.array([-5.,0.,69.,70.,164.,165.,329.,330.]),10)-1000.
    u=np.arange(80,dtype=float)*5
    def query(top,d,cum):return expose(geo,g,top-d,cum)
    unit,e=query(b+u,0.,u)
    np.testing.assert_array_equal(unit,np.tile([0,1,1,2,2,3,3,4],10))
    wrong,_=query(b+u+stock,0.,u)
    if np.all(wrong==unit):raise AssertionError('failed wrong datum detection')
    for dz in (0.,300.,-500.):
        x,y=query(b+u+stock+dz,stock,u+dz)
        np.testing.assert_array_equal(x,unit)
        np.testing.assert_array_equal(y,e)
    assert np.all(query(b-440.,0.,np.zeros_like(u))[0]==0)

def survey(w,s,out):
    record=identify(w)
    path=w.parent/'head'/'primary'/str(s)/'stage6.npz'
    ident=digest(path)
    if ident!=json.loads(path.with_suffix('.json').read_text())['files'][path.name]:
        raise ValueError('I4 inputs')
    here=w.resolve()/'build/engine'
    sys.path.insert(0,str(here))
    import world
    if Path(world.__file__).resolve()!=here/'world.py':raise ValueError('model')
    geo=world.Geology(s)
    test(geo)
    with np.load(path) as f:
        xy,z,d,u,area=[f[k] for k in ('xy','f_bed','f_sed','f_cum','area')]
        land=f['l_ocean']==0
        dry=land&(f['l_mode']==0)&(f['l_H']==0)&(f['l_w']<=z)
    if d.min()< -1.e-9:raise ValueError('stock')
    g=geo.at(xy)
    a,x=expose(geo,g,z,u)
    b,y=expose(geo,g,z-d,u)
    np.testing.assert_array_equal(x[:,d==0],y[:,d==0])
    if (a<b).any():raise ArithmeticError('reversed contact')
    result={}
    for key,mask in dict(all=area>0,land=land,exposed=dry,thin=dry&(d<.05),
                         bare=dry&(d==0.),thick=dry&(d>=1.)).items():
        idx=np.flatnonzero(mask)
        rec=dict(n=len(idx),area_m2=area[mask].sum(),class_change_m2=area[mask&(a!=b)].sum(),
                 into_basement_m2=area[mask&(a>0)&(b==0)].sum())
        if len(idx):
            rec['transition_areas_m2']=np.bincount((5*a+b)[mask],area[mask],minlength=25).reshape(5,5)
            for name,p,q in zip(('erodibility','cohesion','friction_factor'),x,y):
                ratio=q/p
                j=idx[np.argmax(abs(np.log(ratio[idx])))]
                rec[name]=dict(reduced_10_m2=area[mask&(ratio<.9)].sum(),raised_10_m2=area[mask&(ratio>1.1)].sum(),
                    min_ratio=ratio[mask].min(),max_ratio=ratio[mask].max(),
                    largest_factor=dict(node=j,xy_m=xy[j],top_m=z[j],thickness_m=d[j],
                        true_unit=b[j],old_unit=a[j],before=p[j],after=q[j]))
        result[key]=rec
        print(s,key,rec['n'],rec['area_m2'],rec['class_change_m2'],
            [round(rec['erodibility'][k+'_10_m2']) for k in ['reduced','raised']] if len(idx) else [],flush=True)
    write(out,dict(seed=s,input=ident,engine=record,geology=digest(here/'world.py'),
           minimum_loose_m=d.min(),measurements=result))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='cmd',required=True)
    for name in ('prepare','survey','run'):
        q=sub.add_parser(name)
        q.add_argument('w',type=Path)
        if name!='prepare':q.add_argument('s',type=int,choices=SEEDS)
        if name!='run':q.add_argument('out',type=Path)
        else:
            q.add_argument('--start',type=int,default=0)
            q.add_argument('--through',type=int,default=6)
    a=vars(p.parse_args())
    fn={'prepare':prepare,'survey':survey,'run':run}[a.pop('cmd')]
    fn(**a)
