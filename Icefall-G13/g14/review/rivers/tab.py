"""Our squares beside the real ones, by kind of valley."""
import json,glob,sys,os,numpy as np
S=os.environ['COAST_WORK']+'/riv/';D=json.load(open(S+'real/rivers.json'))
def real(kind,c):
    q=sorted([r for f in glob.glob(S+f'real/rf-{c}-?.json') for r in json.load(open(f))],key=lambda r:r['square']);return [r for r in q if D[r['square']]['kind']==kind]
KEYS=sys.argv[3].split(',') if len(sys.argv)>3 else ['falls5_small','falls10_small','falls30_small','falls5_stream','falls10_stream','highest_fall','steps0.5_stream','steps1_stream','steps3_stream','hanging','calm_stream','glide_stream','run_stream','rapid_stream','cascade_stream','steep_stream','gorge_share','gorges_100m','deep_gorges_100m','floor_width_stream','floor_width_river','width2_river','width10_stream','width10_river','wide_floor_share','narrows','width_spread','bends','bank_out_steeper','bank_in_steeper','winding','winding_max','river_islands','side_channels','terraces','terrace_width','flood_width','cut_km_per_km2','cut_channels_per_km2','junctions_per_km2','still_share']
def val(rows,k):
    v=[r.get(k) for r in rows];v=[x for x in v if x is not None];return v
f=lambda x:"-" if x is None or isinstance(x,dict) else ("%.3g"%x)
for kind in(sys.argv[1].split(',') if len(sys.argv)>1 else('steep','mountain','lowland')):
    runs=[r for r in(sys.argv[2].split(',') if len(sys.argv)>2 and sys.argv[2] else sorted(os.listdir(S+'runs'))) if os.path.exists(S+f'runs/{r}/rf-{kind}.json')];O=[json.load(open(S+f'runs/{r}/rf-{kind}.json')) for r in runs]
    print(f'== {kind}'.ljust(25)+''.join(r.rjust(10) for r in runs)+'  | real 1 m: mean (10-90%)'.ljust(34)+'| mean if 20 m |  5 m |  2 m');B={c:real(kind,c) for c in('0','18.46','4.615','1.846')}
    for k in KEYS:
        v=val(B['0'],k);print(k.ljust(25)+''.join(f(o.get(k)).rjust(10) for o in O)+'  | '+(('%.3g (%.3g-%.3g) n=%d'%(np.mean(v),np.percentile(v,10),np.percentile(v,90),len(v))) if v else '-').ljust(30)+' | '+' | '.join(f(np.mean(val(B[c],k))) if val(B[c],k) else '-' for c in('18.46','4.615','1.846')))
