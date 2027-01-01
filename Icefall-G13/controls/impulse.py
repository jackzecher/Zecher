"""Why a steep pixel alone is insufficient. Read-only plane comparison.
On a plane of downhill grade S, launching at u horizontally from the
surface gives z(t)=g t^2/2, intersecting a plane z(t)=S u t at
t=2 S u/g. The plane flight height would be 2 (S u)^2/g.
Real cliffs, convex surfaces and nonhorizontal jets can give different answers.
"""
import sys,csv,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'connected'))
from convey import unpack
g=9.80665
def measure(seed):
    h,_,A=unpack(Path('out/controls')/(seed+'.bin'))
    xf,yf=A['rx'],A['ry']
    offset=A['ctlOffset'].astype(int)
    active=np.zeros(len(xf),bool)
    for a,b,c in h['rivers']:active[a:b-1]=True
    ids=np.flatnonzero(active&(A['rq']>=.03))
    L=np.hypot(xf[ids+1]-xf[ids],yf[ids+1]-yf[ids])
    S=(A['rz'][ids]-A['rz'][ids+1])/L
    u=A['rq'][ids]/A['ctlArea'][offset[ids]]
    flights=2*(u*np.maximum(0,S))**2/g
    rows=[]
    for j in np.argsort(-flights)[:25]:
        i=ids[j]
        rows.append(dict(i=int(i),x=float(xf[i]),y=float(yf[i]),z=float(A['rz'][i]),q_m3s=float(A['rq'][i]),slope=float(S[j]),angle_deg=float(np.rad2deg(np.arctan(S[j]))),length_m=float(L[j]),speed_m_s=float(u[j]),ideal_plane_height_m=float(flights[j]),distance_to_intersection_m=float(2*max(S[j],0)*u[j]*u[j]/g)))
    report=dict(seed=seed,metric='Idealized constant tangent downstream, horizontal launch with no drag. Not a bound on variable terrain or a waterfall detection.',
        eligible=len(ids),eligible_length_km=float(L.sum()/1000),maximum_grade=float(S.max()),median_speed=float(np.median(u)),maximum_speed=float(u.max()),
        near_vertical_angle_over_75=int((S>np.tan(np.deg2rad(75))).sum()),plane_height_ge_30m=int((flights>=30).sum()),plane_height_ge_30m_within_one_piece=int(((flights>=30)&(u*np.sqrt(60/g)<=L)).sum()),top=rows)
    Path(f'evidence/controls/{seed}-plane.json').write_text(json.dumps(report,indent=2))
    print(seed,len(ids),report['maximum_grade'],report['near_vertical_angle_over_75'],rows[0])
for seed in sys.argv[1:]:measure(seed)
