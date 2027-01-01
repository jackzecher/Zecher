"""Compare paired model shifts to build disagreement on each native vertex."""
import csv,gzip,hashlib,io,json,sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
NAMES=['near','ambiguous','opposite','lower','higher']

def bands(a,b,t):
    """0 both within t, 1 sensitive, 2 opposing shifts, 3 lower, 4 higher."""
    d0=b[0]-a[0];d1=b[1]-a[1]
    low=(a.min(axis=0)-b.max(axis=0))>t
    high=(b.min(axis=0)-a.max(axis=0))>t
    flip=((d0>t)&(d1< -t))|((d1>t)&(d0< -t))
    weak=(abs(d0)<=t)&(abs(d1)<=t)
    return np.select([weak,flip,low,high],[0,2,3,4],default=1).astype('u1')

def measure(a,b,level,w,t):
    assert w.ndim==1 and a.shape==b.shape==(2,len(w))
    land=(np.maximum(a.max(axis=0),b.max(axis=0))>level)
    classes=bands(a,b,t)
    records=[]
    for mask in (np.ones_like(land),land):
        sums=np.bincount(classes[mask],weights=w[mask],minlength=5)
        den=float(w[mask].sum())
        assert np.isclose(sums.sum(),den,atol=1e-6,rtol=1e-12)
        records.append([den,*sums,((sums[3]+sums[4])/den if den else None)])
    return records,np.where(land,classes,5)

def reader(root,base,ref,seed):
    s=str(seed)
    folders=[ref/f'full{i}' if seed==281115 else base/f'repeat321/control{i}' for i in range(2)]
    folders+=[base/f'h{i}' if seed==281115 else base/f'repeat321/original{i}' for i in range(2)]
    folders+=[base/'c7'/f'{"history" if seed==281115 else "paired"}{i}' for i in range(2)]
    keys=['legacy0','legacy1','C20','C21','C70','C71']
    dates=[json.loads(x)['ledger'][1] for x in (folders[2]/'records.jsonl').read_text().splitlines()]
    meta=json.loads((HERE/'archive.json').read_text())[s]
    with np.load(root/s/'stage1.npz') as d:area=d['area'];xy=d['xy'];tri=d['tri']
    assert (area>0).all() and abs(float(area.sum())-38400**2)<.0001
    assert hashlib.sha256(xy.astype('<f4').tobytes()+tri.astype('<u2').tobytes()).hexdigest()==meta['mesh_sha256']
    beds=[]
    for folder,key in zip(folders,keys):
        field=np.load(folder/'bed.npy',mmap_mode='r')
        assert hashlib.sha256(field.tobytes()).hexdigest()==meta['fields'][key]
        assert field.shape==(333,len(area)) and np.isfinite(field).all()
        beds.append(field)
    assert len(dates)==332
    return area/1e6,xy,beds,dates

def one(root,base,ref,out,seed):
    w,xy,beds,dates=reader(root,base,ref,seed)
    target=io.StringIO()
    writer=csv.writer(target,lineterminator='\n')
    names=['step','sea_m','effect','cutoff_m','domain','area_km2']+[x+'_km2' for x in NAMES]+['separated_fraction']
    writer.writerow(names)
    final=[];images=[]
    for i,level in enumerate(dates,1):
        z=np.stack([b[i] for b in beds])
        for j,name in ((0,'C2'),(2,'C7')):
            for t in (0,1,10):
                sums,labels=measure(z[j:j+2],z[j+2:j+4],level,w,t)
                for k,domain in enumerate(('all','emerged')):
                    row=[i,level,name,t,domain,*sums[k]]
                    writer.writerow(row)
                    if i==332 and k==1:final.append(dict(zip(names,row)))
                if i==332 and t==1:images.append(labels)
    (out/f'{seed}.csv.gz').write_bytes(gzip.compress(target.getvalue().encode(),mtime=0))
    (out/f'{seed}.json').write_text(json.dumps(final,indent=1,allow_nan=False)+'\n')
    print(seed,[(r['effect'],r['cutoff_m'],round(r['separated_fraction'],3),round(r['opposite_km2'],2)) for r in final],flush=True)
    return xy,images

def plot(data,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    colors=np.array(['#acb6b0','#e9bd62','#932557','#276883','#238259','#102633'])
    fig,ax=plt.subplots(2,2,figsize=(8,8.7),dpi=138,facecolor='#102633')
    fig.subplots_adjust(left=.045,right=.97,bottom=.112,top=.845,hspace=.15,wspace=.02)
    fig.text(.055,.945,'Which changes survive both builds?',fontsize=21,color='white',family='serif')
    fig.text(.055,.905,'END OF STAGE 01    /    2.7 MILLION YEARS AGO     /    120 m MESH',color='#acd5c9',fontsize=9)
    for k,(seed,(xy,images)) in enumerate(data.items()):
        pos=xy/1000-19.2
        for j,y in enumerate(images):
            a=ax[k,j];m=y!=5
            a.set_facecolor('#102633');a.set_aspect('equal')
            a.scatter(*pos[m].T,c=colors[y[m]],s=5.25,lw=0,marker='o')
            a.set(xlim=(-16,16),ylim=(-14.3,14.3))
            assert np.max(abs(pos[m,0]))<16 and np.max(abs(pos[m,1]))<14.3
            a.set_axis_off()
            a.set_title(str(seed)+'    /    '+['F1 → C2','C2 → C2 + C7'][j],color='#faedce',fontsize=10,loc='left')
            a.plot([-15,-10],[-13.4]*2,lw=1.6,color='white')
            a.text(-15,-12.7,'5 km',color='white',fontsize=7)
    names=['Matched shifts ≤1 m','Overlap or gap ≤1 m','Reverses','Lower','Higher']
    fig.legend([Line2D([],[],color=c,marker='o',lw=0) for c in colors],names,
               loc='lower center',bbox_to_anchor=(.5,.052),ncol=5,frameon=False,labelcolor='white',fontsize=9,
               columnspacing=1.1,handletextpad=.18)
    fig.text(.5,.025,'Emergent vertices in any arm. Higher and lower require more than 1 m separation across all build pairings.',ha='center',color='#acd5c9',fontsize=8)
    fig.savefig(out/'sensitivity.png',dpi=138)

def main(root,base,ref,out):
    out.mkdir(exist_ok=True,parents=True)
    plot({s:one(root,base,ref,out,s) for s in (281115,321492)},out)

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
