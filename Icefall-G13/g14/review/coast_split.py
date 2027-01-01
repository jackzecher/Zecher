"""Experiment, not a proposal for production yet: waves attack in parts of at most LIMIT years, each with a wave exposure map of the ground as it is then.
In G13 the map is made once, before the attack. A cliff front then runs inland for the whole step on its first exposure value, although the shallow platform it leaves behind weakens the waves. See STEPS.md.
Everything else stays as it is, sea level included. Steps of LIMIT years or less behave exactly as before.
Run:  python coast_split.py BUILD NEW_BUILD [LIMIT]      NEW_BUILD is an untouched copy of BUILD. LIMIT is 3125 by default.
"""
import hashlib, json, sys
from pathlib import Path

OLD = "        cv=lib.coast13(N,v(M.p),v(M.nb),v(M.L),v(A),v(oc2),v(ex2),v(q['wave']*np.minimum(K,9)**1.6),d(sea),d(dt),v(f['notch']),v(f['bed']),v(f['sed']),v(load),v(f['wear']))\n"
NEW = '''        parts=max(1,int(np.ceil(dt/LIMIT-1e-9)))
        for part in range(parts):
            if parts>1: ex2=np.ascontiguousarray(s.exposure(sea)).copy()
            cv+=lib.coast13(N,v(M.p),v(M.nb),v(M.L),v(A),v(oc2),v(ex2),v(q['wave']*np.minimum(K,9)**1.6),d(sea),d(dt/parts),v(f['notch']),v(f['bed']),v(f['sed']),v(load),v(f['wear']))
'''
AT = '    def reversed_share(s,tol=.08):\n'
METHOD = '''    def exposure(s,sea):
        """Wave exposure of the ground as it is now. The same sums as in advance."""
        from scipy.ndimage import distance_transform_edt as edt
        M=s.mesh;m=160 if s.pitch>45 else 320 if s.pitch>25 else 640; dep=np.ascontiguousarray(sea-M.grid(m,s.f['bed'])); wet=(dep>0).astype('u1').copy(); ld=edt(wet>0)*W/m; wet[(wet>0)&(ld>700)&(dep>30)]=2
        nd=32; an=np.arange(nd)*2*np.pi/nd; ww=.12+np.maximum(0,np.cos(an-(np.pi+np.deg2rad(22))))**2; ww/=ww.sum(); E,Tx,Ty,Tz=(np.zeros((m,m)) for _ in range(4)); lib.fetch(m,d(W/m),v(wet),nd,v(ww),v(an),d(9000.),v(dep),v(E),v(Tx),v(Ty),v(Tz))
        i_=edt(wet!=1,return_indices=True,return_distances=False); near=(ld>0)|(edt(wet==0)*W/m<2.5*W/m); return np.maximum(M.node(gf(np.where(near,E[i_[0],i_[1]],0.),.7)),0)
'''


def main(build, new, limit='3125'):
    a, b = Path(build) / 'engine/form.py', Path(new) / 'engine/form.py'; t = a.read_text(); assert t == b.read_text(), 'NEW_BUILD must be an untouched copy'; assert t.count(OLD) == 1 and t.count(AT) == 1
    b.write_text(t.replace(OLD, NEW.replace('LIMIT', f'{float(limit)}')).replace(AT, METHOD + AT)); print(json.dumps(dict(limit_years=float(limit), form_sha256=hashlib.sha256(b.read_bytes()).hexdigest())))


if __name__ == '__main__':
    main(*sys.argv[1:])
