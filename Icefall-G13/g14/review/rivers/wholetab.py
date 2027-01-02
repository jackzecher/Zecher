"""Our island beside real ones, item by item.  wholetab.py OURS.json [OURS2.json ...]"""
import json,glob,sys,os,numpy as np
S=os.environ['COAST_WORK']+'/riv/whole/';per=159.
SAME={'land_km2','top_m','median_slope','highest_face_m','longest_ridge_km','slope_contrast','main_range_share','u_share','v_share','gorge_share','floor_spread','sea_cliff_30m','sea_cliff_60m','largest_basin_km2','simple_mouths','far_from_rivers','closed_views'}
def real(what='real',top=0):
    R=[json.loads(l) for f in sorted(glob.glob(S+what+'-*.jsonl')) for l in open(f)];p=S+f'more-{what}.jsonl'          # more.py: added counters, and the valleys with every main river followed to the sea
    if os.path.exists(p):
        M={str(q['id']):q for l in open(p) if 'error' not in (q:=json.loads(l))}
        for r in R:r.update({k:v for k,v in M.get(str(r['id']),{}).items() if k!='id'})
    return [r for r in R if 'error' not in r and not r.get('edge') and r['top_m']>=top]
def values(R,k):return np.array([float(r[k])*(1 if k in SAME else per/r['land_km2']) for r in R if r.get(k) is not None])
if __name__=='__main__':
    W=os.environ.get('SET','real');R=real(W,float(os.environ.get('TOP','0')));O=[json.load(open(f)) for f in sys.argv[1:]];print(len(R),'real islands. Counts are per %d km2 of land'%per)
    for k in R[0]:
        if k in('id','coast','lat','lon','area','edge'):continue
        v=values(R,k);lo,md,hi=np.percentile(v,[10,50,90]);o=[x.get(k) for x in O];n=[None if x is None else x*(1 if k in SAME else per/q['land_km2']) for x,q in zip(o,O)]
        print('%-18s ours %-20s real middle %-7s 8 in 10: %s to %s, average %s, any on %d%%   %s'%(k,' '.join('-' if x is None else '%.3g'%x for x in n),'%.3g'%md,'%.3g'%lo,'%.3g'%hi,'%.3g'%v.mean(),100*np.mean(v>0),' '.join('' if x is None else 'ok' if lo<=x<=hi else 'LOW' if x<lo else 'HIGH' for x in n)))
