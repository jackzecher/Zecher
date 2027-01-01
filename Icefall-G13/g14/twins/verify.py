"""Independent terminal check using all four pairwise differences."""
import resource,sys,gzip,csv,json,hashlib,math
import numpy as np
from pathlib import Path
sys.path.insert(0,"g14/twins")
import contrast
run=Path("runs"); where=Path("g14/twins/sensitivity")
scratch=run/"g14-checkpoint/contrast-audit-published"
scratch.mkdir(parents=True,exist_ok=True)
names=['near','ambiguous','opposite','lower','higher']
def direct(arr,sea,t):
    x,y,u,v=(b.astype(np.longdouble) for b in arr)
    dif=[u-x,u-y,v-x,v-y]
    code=np.ones(len(x),np.uint8)
    code[np.logical_and.reduce([d>t for d in dif])]=4
    code[np.logical_and.reduce([d< -t for d in dif])]=3
    def reverse(l,r):
        return (np.sign(l)!=np.sign(r)) & (np.minimum(abs(l),abs(r))>t)
    code[reverse(dif[0],dif[3])]=2
    code[np.maximum(abs(dif[0]),abs(dif[3]))<=t]=0
    anyland=(x>sea)|(y>sea)|(u>sea)|(v>sea)
    stableland=(x>sea)&(y>sea)&(u>sea)&(v>sea)
    crossed=reverse(dif[1],dif[2])
    return code,anyland,stableland,crossed
def check(seed):
 s=str(seed); root=run/'g14-finite';prefix=root/'repeat321'
 folders=([run/'g14-portability'/f'full{j}' for j in range(2)]+[root/f'h{j}' for j in range(2)]+[root/'c7'/f'history{j}' for j in range(2)]
 if seed==281115 else [prefix/f'control{j}' for j in range(2)]+[prefix/f'original{j}' for j in range(2)]+[root/'c7'/f'paired{j}' for j in range(2)])
 with np.load(run/'g14-fabric/output'/s/'stage1.npz') as z:
    weight=z['area']; orig=z['f_bed']; led=z['led'];xy=z['xy'];tri=z['tri']
    assert int(z['seed'])==seed and z['step']==332 and z['t']==-2700000.
    assert len(led)==332 and float(led[-1,0])==-2700000.
 meta=json.load(open('g14/twins/archive.json'))[s]
 assert hashlib.sha256(xy.astype('<f4').tobytes()+tri.astype('<u2').tobytes()).hexdigest()==meta['mesh_sha256']
 assert np.all(weight>0) and abs(math.fsum(weight)-38400**2)<1e-4
 final=[]
 for folder in folders:
    mm=np.load(folder/'bed.npy',mmap_mode='r')
    assert mm.shape==(333,len(weight)) and mm.dtype==np.float64
    if final:assert np.array_equal(mm[0],start)
    else:start=mm[0].copy()
    last=mm[332].copy();del mm;final.append(last)
    assert np.isfinite(last).all()
    rec=folder/'records.jsonl'
    if rec.is_file():
       with open(rec) as file:
        for i,line in enumerate(file):
            r=json.loads(line)
            assert r['step']==i+1 and np.array_equal(r['ledger'][:3],led[i,:3]),(seed,folder,i)
       assert i==331 and r['bed']==hashlib.sha256(last.tobytes()).hexdigest()[:16]
 assert np.array_equal(final[0],orig)
 rows={}
 with gzip.open(where/(s+'.csv.gz'),'rt') as f:
    for row in csv.DictReader(f):
       key=(int(row['step']),row['effect'],int(row['cutoff_m']),row['domain'])
       assert key not in rows and float(row['sea_m'])==led[key[0]-1,1]
       rows[key]=row
 assert set(rows)=={(k,e,t,g) for k in range(1,333) for e in ('C2','C7') for t in (0,1,10) for g in ('all','emerged')}
 js=json.load(open(where/(s+'.json')))
 assert len(js)==6
 peak_area=peak_frac=0.
 report=[]
 for e,four in [('C2',final[:4]),('C7',final[2:])]:
    for t in [0,1,10]:
       code,land,every,rev=direct(four,led[-1,1],t)
       ref,observed=contrast.measure(np.stack(four[:2]),np.stack(four[2:]),led[-1,1],weight*1.e-6,t)
       assert np.array_equal(code,contrast.bands(np.stack(four[:2]),np.stack(four[2:]),t))
       assert np.array_equal(observed,np.where(land,code,5))
       assert np.max(abs(xy[land]/1000-19.2),axis=0)[0]<16 and np.max(abs(xy[land]/1000-19.2),axis=0)[1]<14.3
       def area(sel):return math.fsum(weight[sel])/1e6
       for dom,mask in [('all',np.ones_like(land)),('emerged',land)]:
          row=rows[332,e,t,dom]
          den=area(mask)
          values={name+'_km2':area(mask&(code==c)) for c,name in enumerate(names)}
          values['area_km2']=den
          part=area(mask&(code>=3))/den
          values['separated_fraction']=part
          for key,v in values.items():
              diff=abs(v-float(row[key]))
              if key=='separated_fraction':peak_frac=max(peak_frac,diff)
              else:peak_area=max(peak_area,diff)
              if dom=='emerged':
                  endpoint=next(j for j in js if j['effect']==e and j['cutoff_m']==t)
                  assert endpoint['step']==332 and endpoint['domain']==dom and endpoint['sea_m']==led[-1,1]
                  assert float(row[key])==endpoint[key]
          report.append(dict(effect=e,cutoff=t,domain=dom,**values))
          if dom=='emerged' and t==1:
              print(seed,e,"fraction",part,"area",den,"uniformly emerged",area(every),"near but crossed reversal",area(mask&(code==0)&rev),"opposite",area(mask&(code==2)),"counts",np.bincount(code[mask],minlength=5).tolist(),flush=True)
 assert peak_frac<1e-12 and peak_area<1e-9
 print(seed,'rows',len(rows),'max_area_error',peak_area,'max_frac_error',peak_frac,'rss_kib',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
 (scratch/(s+'.json')).write_text(json.dumps(report,indent=1,allow_nan=False))
if __name__=='__main__':
    for seed in (281115,321492):check(seed)
