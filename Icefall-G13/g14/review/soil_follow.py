"""Experiment, not a proposal for production yet: soil forms while it is being carried off.
G13 makes soil once per step as if none of it left during the step, so in long steps a soil cover shields rock that rivers and slides keep clearing. Here each place remembers which share of its soil
was gone by the next step. That gives a steady rate of loss k, and the soil made in the step follows dz/dt = P exp(-z/h) - k z with the model's own P and h (0.45 m). Without loss, or for very short steps,
this is the formula of the model. The soil stays in place until the other processes move it, as before. After a change of mesh the first step uses the old formula. See STEPS.md.
Run:  python soil_follow.py BUILD NEW_BUILD [RATE]      NEW_BUILD is an untouched copy of BUILD, which may already hold coast_split.py. RATE multiplies the model's own soil rate of 0.35 mm a year, for sensitivity tests.
"""
import hashlib, json, sys
from pathlib import Path

OLD = "        lib.creep(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(skip),v(prod),"
NEW = "        prod=s.follow(skip,prod,dt)\n" + OLD
AT = '    def reversed_share(s,tol=.08):\n'
METHOD = '''    def follow(s,skip,prod,dt,h0=.45):
        """The production rate for which creep makes as much soil as forms in dt while the same share of soil is lost as since the last step."""
        N=s.mesh.N; P=prod.copy(); on=(skip==0)&(P>0); s0=s.f['sed'].copy(); k=np.zeros(N); had=getattr(s,'had',None)
        if had is not None and len(had)==N: m=on&(had>1e-6); k[m]=-np.log(np.maximum(1-np.maximum(1-s0[m]/had[m],0),1e-9))/s.span
        i=np.flatnonzero(on&(s0<5)&(k>0)); z=s0[i].copy(); made=np.zeros(len(i)); parts=32 if dt>3000 else 8; h=dt/parts; keep=np.exp(-k[i]*h)
        for _ in range(parts): g=h0*np.log1p(P[i]*h*np.exp(-z/h0)/h0); made+=g; z=(z+g)*keep
        plain=h0*np.log1p(P*dt*np.exp(-s0/h0)/h0); G=plain.copy(); G[i]=np.maximum(made,plain[i]); P[i]=h0*np.expm1(G[i]/h0)*np.exp(s0[i]/h0)/dt
        s.had=np.where(on,s0+G,0.); s.span=dt; return P
'''


def main(build, new, rate='1'):
    a, b = Path(build) / 'engine/form.py', Path(new) / 'engine/form.py'; t = a.read_text(); assert t == b.read_text(), 'NEW_BUILD must be an untouched copy'; assert t.count(OLD) == 1 and t.count(AT) == 1
    t = t.replace(OLD, NEW).replace(AT, METHOD + AT)
    if float(rate) != 1: assert t.count('prod=3.5e-4,') == 1; t = t.replace('prod=3.5e-4,', f'prod={3.5e-4 * float(rate):.6g},')
    b.write_text(t); print(json.dumps(dict(form_sha256=hashlib.sha256(b.read_bytes()).hexdigest())))


if __name__ == '__main__':
    main(*sys.argv[1:])
