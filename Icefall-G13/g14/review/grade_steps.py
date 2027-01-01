"""Which process turns a river link uphill within a step, and what becomes of that link? Forms stage 1 with steps.py and looks after every process. The island is not changed by looking.
Run:  python grade_steps.py BUILD SEED OUT STEP [options of steps.py]      writes grade.json into OUT
A link is an ordinary inland river point and the point it drains to, both neither lake, ice nor sea, as routed in this step. It counts as uphill when the lower end lies more than 8 cm above the upper end, as in form.reversed_share.
Shares are weighted by the water of the link and averaged over steps. Water counts again on every link along a river. last_made: the process after which a link that is uphill at the end became uphill for the last time. Fate: a fresh routing on the ground at the end of the step, at the same sea level. under_sea or stands_in_water: one end or both. The tests come in that order.
"""
import ctypes as ct, json, sys
from pathlib import Path
import numpy as np
import steps

TOL = .08


class Grade(steps.Books):
    last = None
    def __init__(s, lib, draw): super().__init__(lib, draw); s.__dict__.update(rows=[], net=None, link=None); Grade.last = s
    def __getattr__(s, k):
        f = super().__getattr__(k); N = lambda a: a[0]; view = lambda q, n, c=ct.c_double: np.ctypeslib.as_array(ct.cast(q, ct.POINTER(c)), (n,))
        if k == 'route':
            def call(*a):
                r = f(*a); n = a[0]; s.net = dict(sea=a[7].value, ice=view(a[5], n).copy(), rim=a[6], ocean=view(a[8], n, ct.c_uint8).copy(), rec=view(a[10], n, ct.c_int32).copy()); s.link = None; return r
        elif k in steps.MOVERS:
            def call(*a):
                if k == 'fluvial13' and s.net and s.link is None:
                    n = a[0]; mode, q = view(a[6], n, ct.c_uint8), view(a[8], n); o, rec = s.net['ocean'], s.net['rec']; i = np.flatnonzero((o == 0) & (mode == 0) & (rec != np.arange(n))); i = i[(o[rec[i]] == 0) & (mode[rec[i]] == 0)]; s.link = i, rec[i], q[i].copy(); s.up = s.uphill(); s.who = np.full(len(i), -1); s.row = dict(year=float(s.isl.t), links=len(i), start=s.share(s.up), made={}, healed={}, count_made={}, deep={})
                r = f(*a)
                if s.link is not None: s.look(k)
                return r
        else: return f
        return call
    def drop(s): b = s.isl.f['bed']; return b[s.link[0]] - b[s.link[1]]
    def uphill(s): return s.drop() < -TOL
    def share(s, m): q = s.link[2]; return float(q[m].sum() / max(q.sum(), 1e-9))
    def look(s, k):
        d = s.drop(); u = d < -TOL; new, gone = u & ~s.up, s.up & ~u; R = s.row
        for key, v in (('made', s.share(new)), ('healed', s.share(gone)), ('count_made', int(new.sum()))): R[key][k] = R[key].get(k, 0) + v
        s.who[new] = steps.MOVERS.index(k)
        if new.any(): R['deep'][k] = max(R['deep'].get(k, 0.), float(-d[new].min()))
        R['after_' + k] = s.share(u); R['count_after_' + k] = int(u.sum()); s.up = u
    def finish(s):
        if s.link is None or not len(s.link[0]): return
        I, M, v, d = s.isl, s.isl.mesh, sys.modules['form'].v, sys.modules['form'].d; n = M.N; u = s.uphill(); o, w, ln = np.empty(n, 'u1'), np.empty(n), np.empty(n); rc, od = np.empty(n, 'i4'), np.empty(n, 'i4'); lib = s.lib
        while hasattr(lib, 'lib'): lib = lib.lib
        lib.route(n, v(M.p), v(M.nb), v(M.L), v(I.f['bed']), v(s.net['ice']), v(M.rim), d(s.net['sea']), v(o), v(w), v(rc), v(ln), v(od)); i, r, q = s.link; b = I.f['bed']; sea = (o[i] == 1) | (o[r] == 1); pond = ~sea & ((w[i] - b[i] > .05) | (w[r] - b[r] > .05)); new = ~pond & ~sea & (rc[i] != r); same = ~pond & ~sea & (rc[i] == r)
        R = s.row; R['end'] = s.share(u); R['links_end'] = int(u.sum()); R['fate'] = {k: s.share(u & m) for k, m in (('stands_in_water', pond), ('takes_another_way', new), ('same_way', same), ('under_sea', sea))}; R['last_made'] = {steps.MOVERS[m]: [int((u & (s.who == m)).sum()), s.share(u & (s.who == m))] for m in np.unique(s.who[u])}; R['strict'] = [int((s.drop() <= 0).sum()), s.share(s.drop() <= 0)]; R['links_fate'] = {k: int((u & m).sum()) for k, m in (('stands_in_water', pond), ('takes_another_way', new), ('same_way', same), ('under_sea', sea))}; R['all_links_new_way'] = s.share(new); R['all_links_stand_in_water'] = s.share(pond); R['water'] = float(q.sum()); s.rows.append(R); s.link = None


def main(build, seed, out, step, *opt):
    steps.Books = Grade; sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form; go = form.Island.advance
    def advance(I, dt): r = go(I, dt); Grade.last.finish(); return r
    form.Island.advance = advance; steps.main(build, seed, out, step, *opt); R = Grade.last.rows; K = sorted({k for r in R for k in r['made']}); mean = lambda f: float(np.mean([f(r) for r in R]))
    rep = dict(seed=int(seed), step=float(step), options=opt, steps_with_links=len(R), start=mean(lambda r: r['start']), end=mean(lambda r: r['end']), made={k: mean(lambda r: r['made'].get(k, 0)) for k in K}, healed={k: mean(lambda r: r['healed'].get(k, 0)) for k in K}, links_made={k: int(sum(r['count_made'].get(k, 0) for r in R)) for k in K}, deepest_m={k: max(r['deep'].get(k, 0) for r in R) for k in K}, fate={k: mean(lambda r: r['fate'][k]) for k in R[0]['fate']}, all_links_new_way=mean(lambda r: r['all_links_new_way']), all_links_stand_in_water=mean(lambda r: r['all_links_stand_in_water']), end_without_sea=mean(lambda r: r['end'] - r['fate']['under_sea']), last_made={k: [int(sum(r['last_made'].get(k, [0, 0])[0] for r in R)), mean(lambda r: r['last_made'].get(k, [0, 0])[1])] for k in sorted({k for r in R for k in r['last_made']})}, all_links=int(sum(r['links'] for r in R)), links_end=int(sum(r['links_end'] for r in R)), pooled_end=float(sum(r['end'] * r['water'] for r in R) / sum(r['water'] for r in R)), links_fate={k: int(sum(r['links_fate'][k] for r in R)) for k in R[0]['links_fate']}, last30_end=float(np.mean([r['end'] for r in R[-30:]])), rows=R)
    (Path(out) / 'grade.json').write_text(json.dumps(rep, indent=1)); print({k: v for k, v in rep.items() if k != 'rows'})


if __name__ == '__main__': main(*sys.argv[1:])
