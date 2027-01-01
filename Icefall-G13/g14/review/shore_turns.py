"""Experiment, not a proposal for production yet: within a step, wave attack and laying down what the waves broke off take turns of at most LIMIT years, each at the sea level of its own date. See SHORE_TURNS.md.
Before, all debris of a step was laid down only after the whole attack. What is sea is drawn anew before every turn, because debris can fill shallow water. What rivers bring is laid down in the last turn, at the level of the step.
Steps of LIMIT years or less behave exactly as before. That is stages 4 to 6 with the standard clock.
With river, every turn also lays down an equal part of the river load, and load from a mouth that is no longer connected sea follows the fresh route to the first point that is. This part acts in every step, however short. So does drawing the sea anew before the attack: without that, debris of the short steps landed on points that had risen out of the sea since the routing. That was the failed first version, see SHORE_TURNS.md.
With fresh, only together with river, the map of wave exposure is drawn anew before every attack in short steps too. Otherwise a step with a single attack uses the map of the model, which is renewed every sixth step or when the sea has moved 10 m, 4 m on the fine meshes.
With spread, only together with river, every turn also spreads shore sand for its own share of the time, at its own sea level, instead of once at the end for the whole step. Steps with a single turn are not changed by it. spread=YEARS does so only in steps of at most that length.
With debris=F the waves attack with GPT's coast_debris (T12), a swash band of 1.1 m and the fraction F. F = 0 is GPT's sand bar rule (T6). The compiled rule is taken from DEBRIS_LIB at run time, see bar_rule.py.
Run:  python shore_turns.py BUILD NEW_BUILD [river] [fresh] [spread[=YEARS]] [debris=F] [limit=YEARS]      NEW_BUILD is an untouched copy of BUILD, which must already hold coast_split.py. LIMIT is taken from there unless given.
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
RIVER = '''        early=np.zeros(8); share=load/parts
        for part in range(parts):
            last=part==parts-1; z_=sea if last else world.sealevel(t0+(part+1)*dt/parts); own=np.zeros(N)
            oc2=s.wet_at(z_,H)[0]
            if parts>1: ex2=np.ascontiguousarray(s.exposure(z_)).copy()
            cv+=lib.coast13(N,v(M.p),v(M.nb),v(M.L),v(A),v(oc2),v(ex2),v(q['wave']*np.minimum(K,9)**1.6),d(z_),d(dt/parts),v(f['notch']),v(f['bed']),v(f['sed']),v(own),v(f['wear']))
            oc2,way=s.wet_at(z_,H); mine,flow=s.carry(share,oc2,ocean,way,np.maximum(Q,1e-3)); own+=mine
            if last: load[:]=own
            else:
                mb=np.zeros(8);lib.mouths13(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(M.fw),v(A),v(oc2),v(M.rim),v(H),v(way),v(flow),v(ex2),v(own),d(q['coarse']),d(z_),v(f['bed']),v(f['sed']),v(mb)); early+=mb
'''
SAND = '''                if both and dt<=UPTO:
                    dp_=np.maximum(z_-f['bed'],0); nb_=np.zeros(N,bool); lib.g14_adjacent(N,v(M.p),v(M.nb),v(oc2),v(nb_)); lk_=(ocean==0)&(oc2==0)&((w-bed_routed-H>.05)|(H>5)&(w-f['bed']>.08))
                    mob_=np.where(oc2==1,q['Kw']*ex2*np.exp(-dp_/q['zw'])+.6*np.exp(-dp_/30.),np.where(lk_,6.*np.clip((w-f['bed'])/3.,0,1),0.)); mob_=np.where((oc2==0)&nb_&(f['bed']<z_+2.2)&(f['sed']>.8),.5*q['Kw']*ex2+4.,mob_); me_=np.zeros(8)
                    it_=lib.spread_pc(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(mob_),v(shoreface(M,None,f['bed'],z_,((dp_<25)&(oc2==1)|nb_)&(f['bed']<z_+4),s.pitch)),d(dts/parts),900,v(f['bed']),v(f['sed']),d(1.),v(me_))
                    if it_<0 or not np.isfinite(me_).all() or me_[3]>=me_[4]: raise ArithmeticError(f'Unconverged spreading within a step at {t1}, code {it_}, {me_}')
'''
DTS = ",s.pitch)),d(dts),900,"
RULE = '''
import os as _os
_rule = ct.CDLL(_os.environ['DEBRIS_LIB']).coast_debris; _rule.restype = ct.c_double; fallen = np.zeros(18)
def _attack(*a):
    k = np.zeros(18); r = _rule(*a, d(1.1), d(FRACTION), v(k)); fallen[:] += k; return r
lib.coast13 = _attack
'''
AT = '    def exposure(s,sea):\n'
METHOD = '''    def wet_at(s,z,H):
        """What is connected sea at level z on the ground as it is now."""
        M=s.mesh;N=M.N; o=np.empty(N,'u1');w=np.empty(N);rc=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4')
        lib.route(N,v(M.p),v(M.nb),v(M.L),v(s.f['bed']),v(H),v(M.rim),d(z),v(o),v(w),v(rc),v(ln),v(od)); return o
'''
METHOD_RIVER = METHOD.replace('return o\n', 'return o,rc\n') + '''    def carry(s,R,o,old,rc,Q):
        """River load from mouths that are no longer connected sea goes along the fresh route to the first point that is."""
        flow=Q.copy(); out=R.copy(); x=np.flatnonzero((R>0)&(o==0)&(old==1)); at=x.copy()
        while True:
            go=(o[at]==0)&(rc[at]>=0)&(rc[at]!=at)
            if not go.any(): break
            at[go]=rc[at[go]]; np.maximum.at(flow,at[go],Q[x[go]])
        ok=o[at]==1; out[x[ok]]=0.; np.add.at(out,at[ok],R[x[ok]]); return out,flow
'''


def main(build, new, *opt):
    a, b = Path(build) / 'engine/form.py', Path(new) / 'engine/form.py'; t = a.read_text(); assert t == b.read_text(), 'NEW_BUILD must be an untouched copy'; river = 'river' in opt; limit = [x[6:] for x in opt if x.startswith('limit=')]
    old = START + FRESH + CUT; assert t.count(old) == 1 and t.count(LAY) == 1 and t.count(AT) == 1, 'coast_split.py is missing or the engine has changed'
    again = 'fresh' in opt; sand = [x for x in opt if x.startswith('spread')]; upto = (sand[0].split('=') + ['1e9'])[1] if sand else '0'; assert river or not (again or sand); turn = RIVER + SAND.replace('UPTO', upto) if sand else RIVER; mine = turn.replace('if parts>1: ex2=', 'ex2='); t = t.replace(old, (mine if again else turn) if river else NEW); assert t.count(DTS) == 1 or not sand; t = t.replace(DTS, DTS.replace('dts', f'dts/(parts if dt<={upto} else 1)')) if sand else t; t = t.replace(LAY, (LAY.replace('v(rec),v(Q)', 'v(way),v(flow)') if river else LAY)[:-1] + '; mb+=early\n').replace(AT, (METHOD_RIVER if river else METHOD) + AT); cut = re.compile(r'np\.ceil\(dt/([\d.]+)-1e-9\)')
    if limit: t = cut.sub(f'np.ceil(dt/{float(limit[0])}-1e-9)', t, count=1)
    left = [x[7:] for x in opt if x.startswith('debris=')]; end = "\nif __name__=="; assert t.count(end) == 1
    if left: t = t.replace(end, RULE.replace('FRACTION', str(float(left[0]))) + end)
    b.write_text(t); print(json.dumps(dict(river=river, fresh=again, debris=left[0] if left else None, spread_up_to_years=float(upto), limit_years=float(cut.search(t).group(1)), form_sha256=hashlib.sha256(b.read_bytes()).hexdigest())))


if __name__ == '__main__':
    main(*sys.argv[1:])
