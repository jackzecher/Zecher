"""Experiment, not a proposal for production yet: within a step, wave attack and laying down what the waves broke off take turns of at most LIMIT years, each at the sea level of its own date. See SHORE_TURNS.md.
Before, all debris of a step was laid down only after the whole attack. What is sea is drawn anew before every turn, because debris can fill shallow water. What rivers bring is laid down in the last turn, at the level of the step.
Steps of LIMIT years or less behave exactly as before. That is stages 4 to 6 with the standard clock.
Run:  python shore_turns.py BUILD NEW_BUILD      NEW_BUILD is an untouched copy of BUILD, which must already hold coast_split.py. LIMIT is taken from there.
"""
import hashlib, json, re, sys
from pathlib import Path

START = "        for part in range(parts):\n"
CUT = "            cv+=lib.coast13(N,v(M.p),v(M.nb),v(M.L),v(A),v(oc2),v(ex2),v(q['wave']*np.minimum(K,9)**1.6),d(sea),d(dt/parts),v(f['notch']),v(f['bed']),v(f['sed']),v(load),v(f['wear']))\n"
LAY = "        mb=np.zeros(8);lib.mouths13(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(M.fw),v(A),v(oc2),v(M.rim),v(H),v(rec),v(Q),v(ex2),v(load),d(q['coarse']),d(sea),v(f['bed']),v(f['sed']),v(mb))\n"
FRESH = "            if parts>1: ex2=np.ascontiguousarray(s.exposure(sea)).copy()\n"
NEW = '''        early=np.zeros(8); nobody=np.arange(N,dtype='i4'); none=np.zeros(N)
        for part in range(parts):
            last=part==parts-1; z_=sea if last else world.sealevel(t0+(part+1)*dt/parts); own=np.zeros(N)
            if parts>1: oc2=s.wet_at(z_,H); ex2=np.ascontiguousarray(s.exposure(z_)).copy()
            cv+=lib.coast13(N,v(M.p),v(M.nb),v(M.L),v(A),v(oc2),v(ex2),v(q['wave']*np.minimum(K,9)**1.6),d(z_),d(dt/parts),v(f['notch']),v(f['bed']),v(f['sed']),v(own),v(f['wear']))
            if last: load+=own
            else:
                mb=np.zeros(8);lib.mouths13(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(M.fw),v(A),v(oc2),v(M.rim),v(H),v(nobody),v(none),v(ex2),v(own),d(q['coarse']),d(z_),v(f['bed']),v(f['sed']),v(mb)); early+=mb
'''
AT = '    def exposure(s,sea):\n'
METHOD = '''    def wet_at(s,z,H):
        """What is connected sea at level z on the ground as it is now."""
        M=s.mesh;N=M.N; o=np.empty(N,'u1');w=np.empty(N);rc=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4')
        lib.route(N,v(M.p),v(M.nb),v(M.L),v(s.f['bed']),v(H),v(M.rim),d(z),v(o),v(w),v(rc),v(ln),v(od)); return o
'''


def main(build, new):
    a, b = Path(build) / 'engine/form.py', Path(new) / 'engine/form.py'; t = a.read_text(); assert t == b.read_text(), 'NEW_BUILD must be an untouched copy'
    old = START + FRESH + CUT; assert t.count(old) == 1 and t.count(LAY) == 1 and t.count(AT) == 1, 'coast_split.py is missing or the engine has changed'
    b.write_text(t.replace(old, NEW).replace(LAY, LAY[:-1] + '; mb+=early\n').replace(AT, METHOD + AT)); print(json.dumps(dict(limit_years=float(re.search(r'np\.ceil\(dt/([\d.]+)-1e-9\)', t).group(1)), form_sha256=hashlib.sha256(b.read_bytes()).hexdigest())))


if __name__ == '__main__':
    main(*sys.argv[1:])
