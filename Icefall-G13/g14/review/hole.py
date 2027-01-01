"""Why does ice dig a deep hole on 281115 with F1? Repeat stage 5 (60,000 to 22,000 years ago) from the saved stage 4 and book every process. Engine files are not changed on disk.
Three places in form.py are replaced in memory: the limit on rock cut per step, the years of ice flow per step, and one added read-only note after the ice cut. With the defaults all three give the original numbers, which `parity` checks bit for bit.

Run:  python hole.py BUILD STAGE4.npz REF OUT STEP [cap=30|60|120|rate] [ice=ship|share|full] [draw=N] [sealed=book|stop]
  REF    folder of the original F1 run (stage4.npz, stage5.npz): fixes the footprint for every run
  cap    metres of rock per step. rate = 30 m per 750 years at any step
  ice    ship = 200 to 400 years per step as in form.py. share = 400/750 of the step. full = the whole step
  draw   shifts every random seed
  sealed a place is sealed if water at the highest pressure the ice can hold (bed + 0.917 ice thickness) stays below the lowest rim on any way to the sea. The rim level comes from the model's own routing, run on the bed without ice.
         book = only count what the ice cuts there. stop = also set that cut to zero, as an experiment. Places that become sealed during a step are caught one step later
Footprint: nodes within 1.5 km of (21.5, 17.3) km whose rock sank more than 100 m against uplift in the original F1 stage 5. Control: 1.5 km around (20.0, 20.75) km. A node of another mesh belongs to the footprint if its nearest F1 node does.
"""
import ctypes as ct, json, os, sys, types
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ[k] = '1'
import numpy as np
from scipy.spatial import cKDTree

MOVERS = 'fluvial13 dump lateral chutes slips creep slides repose coast13 mouths13 drift spread_pc'.split()


def engine(build):
    p = Path(build).resolve() / 'engine' / 'form.py'; sys.path.insert(0, str(p.parent)); t = p.read_text()
    for a, b in (('yrs=float(np.clip(dt,200,400)) if s.pitch<45 else 250.', 'yrs=s.iceyears(dt)'), ('np.minimum(rk*(dt-ts),30.)', 'np.minimum(rk*(dt-ts),s.cap(dt))'), ("v(gl)); f['glac']+=gl\n", "v(gl)); s.seal(gl,H,sea); f['glac']+=gl; s.note(dt,H,K,u,rk,so,ts,gl,iced)\n")):
        assert t.count(a) == 1, a; t = t.replace(a, b)
    m = types.ModuleType('form'); m.__file__ = str(p); sys.modules['form'] = m; exec(compile(t, str(p), 'exec'), m.__dict__); return m


def rock(z): return z['f_bed'] - z['f_sed']


def regions(ref, xy):
    with np.load(Path(ref) / 'stage4.npz') as a, np.load(Path(ref) / 'stage5.npz') as b:
        assert np.array_equal(a['xy'], b['xy']); x = b['xy']; near = np.hypot(*(x - [21500, 17300]).T) < 1500; foot = near & (rock(a) - rock(b) + b['f_cum'] - a['f_cum'] > 100)
    return dict(footprint=np.where(foot[cKDTree(x).query(xy)[1]])[0], control=np.where(np.hypot(*(xy - [20000, 20750]).T) < 1500)[0], whole=np.arange(len(xy)))


class Books:
    """Passes every engine call through. Measures what each mover does to rock and loose material, and shifts random seeds if asked."""
    def __init__(s, lib, isl, reg, draw): s.lib, s.isl, s.reg, s.draw, s.now = lib, isl, reg, draw, {}
    def __getattr__(s, k):
        f = getattr(s.lib, k)
        def call(*a):
            if s.draw: a = tuple(ct.c_uint64(x.value + s.draw * 10 ** 12) if isinstance(x, ct.c_uint64) else x for x in a)
            if k not in MOVERS: return f(*a)
            F = s.isl.f; b, d = F['bed'].copy(), F['sed'].copy(); r = f(*a); A = s.isl.mesh.area; dr, ds = (F['bed'] - F['sed'] - b + d) * A, (F['sed'] - d) * A
            for n, i in s.reg.items():
                if k == 'fluvial13' and s.isl.iced is not None:
                    on = s.isl.iced[i]; parts = (('ice', i[on]), ('rivers', i[~on]))
                else: parts = ((dict(fluvial13='rivers').get(k, k), i),)
                for name, j in parts: q = s.now[n].setdefault(name, [0., 0.]); q[0] += dr[j].sum() / 1e6; q[1] += ds[j].sum() / 1e6
            return r
        return call


def main(build, src, ref, out, step, *opt):
    o = dict(cap='30', ice='ship', draw='0', sealed='book'); o.update(x.split('=') for x in opt); step = float(step); form = engine(build); out = Path(out); out.mkdir(parents=True)
    I = form.Island.load(src, out); I.rainN = I.mesh.node(I.R); I.snap = {}; I.shot = lambda: None; I.iced = None; A = I.mesh.area; f = I.f
    I.cap = (lambda dt: 30. * dt / 750) if o['cap'] == 'rate' else (lambda dt, c=float(o['cap']): c)
    I.iceyears = dict(ship=lambda dt: float(np.clip(dt, 200, 400)), share=lambda dt: dt * 400 / 750, full=lambda dt: dt)[o['ice']]
    reg = regions(ref, I.mesh.xy); bk = Books(form.lib, I, reg, int(o['draw'])); form.lib = bk; steps = []; tot = lambda q, i: float((q * A)[i].sum() / 1e6)

    def seal(gl, H, sea):
        N = len(A); M = I.mesh; v, d = form.v, form.d; oc = np.empty(N, 'u1'); w, ln = np.empty(N), np.empty(N); rec, od = np.empty(N, 'i4'), np.empty(N, 'i4')
        bk.lib.route(N, v(M.p), v(M.nb), v(M.L), v(f['bed']), v(np.zeros(N)), v(M.rim), d(sea), v(oc), v(w), v(rec), v(ln), v(od)); under = (H > 5) & (oc == 0); shut = under & (f['bed'] + .917 * H < w - .1)
        I.shut = {n: dict(sealed_cut=tot(np.where(shut, gl, 0), i), sealed_km2=float(A[i][shut[i]].sum() / 1e6), rim_above_ice_surface_km2=float(A[i][(under & (f['bed'] + H < w - .1))[i]].sum() / 1e6), deepest_below_rim=float(np.where(under, w - f['bed'], 0)[i].max())) for n, i in reg.items()}
        if o['sealed'] == 'stop': gl[shut] = 0
    I.seal = seal; I.shut = {}

    def note(dt, H, K, u, rk, so, ts, gl, iced):
        cap = I.cap(dt); deep, loose = rk * (dt - ts), so * ts; pre = np.where(iced, np.minimum(loose, .4 * H) + np.minimum(deep, cap), 0.); I.iced = iced.copy(); hard = np.where(iced, I.par['Kg'] * u * u * np.maximum(K - 6, 0) * dt, 0.)
        for n, i in reg.items():
            j = i[iced[i]]; w = A[j].sum(); bk.now[n]['limits'] = dict(rock_law=tot(rk * dt, i), lost_time_to_loose=tot(rk * ts, i), lost_to_step_cap=tot(np.maximum(deep - cap, 0), i), lost_to_hardness_cap=tot(hard, i), loose_law=tot(loose, i), loose_lost_to_ice_depth=tot(np.maximum(loose - .4 * H, 0), i),
                lost_to_meltwater=tot(pre - gl, i), cut=tot(gl, i), iced_km2=float(w / 1e6), at_step_cap_km2=float(A[j][deep[j] > cap].sum() / 1e6), at_meltwater_km2=float(A[j][(pre - gl)[j] > 1e-9].sum() / 1e6), slide_mean=float((u * A)[j].sum() / max(w, 1e-9)), slide_max=float(u[j].max()) if len(j) else 0., erodibility=float((K * A)[j].sum() / max(w, 1e-9)))
    I.note = note; go = I.advance; r0, c0, s0 = f['bed'] - f['sed'], f['cum'].copy(), f['sed'].copy()

    def advance(dt):
        bk.now = {n: {} for n in reg}; I.iced = None; I.shut = {}; rb, sb, cb = f['bed'] - f['sed'], f['sed'].copy(), f['cum'].copy(); led = go(dt); H = I.last['H']; row = dict(year=I.t, step=dt, sea=led[1], cold=float(form.world.cold(I.t)), mass_error=led[6])
        for n, i in reg.items():
            lim = bk.now[n].pop('limits', None); r = f['bed'] - f['sed']
            row[n] = dict(lowest_rock=float(r[i].min()), thickest_loose=float(f['sed'][i].max()), loose_Mm3=tot(f['sed'], i), on_ice_Mm3=tot(f['onice'] + f['pend'], i), ice_Mm3=tot(H, i), ice_max=float(H[i].max()), rock_change=tot(r - rb - f['cum'] + cb, i), loose_change=tot(f['sed'] - sb, i), movers={k: [round(x, 4) for x in v] for k, v in bk.now[n].items()}, limits=lim, sealed=I.shut.get(n))
        steps.append(row); return led
    I.advance = advance; I.run([(I.pitch, -22000., step)]); r = f['bed'] - f['sed']
    ends = {n: dict(area_km2=float(A[i].sum() / 1e6), rock_lost_Mm3=tot(r0 - r + f['cum'] - c0, i), uplift_Mm3=tot(f['cum'] - c0, i), loose_before_Mm3=tot(s0, i), loose_after_Mm3=tot(f['sed'], i), lowest_rock_before=float(r0[i].min()), lowest_rock=float(r[i].min()), land_rock_below_sea_level_minus_50m_km2=float(A[i][(r[i] < -50) & (f['bed'][i] > I.last['sea'])].sum() / 1e6),
        rock_by_mover={k: round(sum(t[n]['movers'].get(k, [0, 0])[0] for t in steps), 2) for k in dict.fromkeys(x for t in steps for x in t[n]['movers'])}, loose_by_mover={k: round(sum(t[n]['movers'].get(k, [0, 0])[1] for t in steps), 2) for k in dict.fromkeys(x for t in steps for x in t[n]['movers'])},
        sealed_cut_Mm3=round(sum(t[n]['sealed']['sealed_cut'] for t in steps if t[n]['sealed']), 2),
        limits={k: round(sum(t[n]['limits'][k] for t in steps if t[n]['limits']), 2) for k in 'rock_law lost_time_to_loose lost_to_step_cap lost_to_hardness_cap loose_law loose_lost_to_ice_depth lost_to_meltwater cut'.split()}) for n, i in reg.items()}
    same = None; five = Path(src).parent / 'stage5.npz'
    if step == 750 and not opt and five.exists():
        with np.load(five) as z: same = {k: bool(np.array_equal(z['f_' + k], f[k])) for k in ('bed', 'sed', 'cum', 'glac', 'slid', 'river', 'onice')}; same['ice'] = bool(np.array_equal(z['H'], I.H))
    (out / 'run.json').write_text(json.dumps(dict(step=step, options=o, steps_taken=len(steps), parity=same, worst_mass_error=max(abs(t['mass_error']) for t in steps), end=ends, steps=steps), indent=1)); np.savez_compressed(out / 'end.npz', xy=I.mesh.xy, area=A, bed=f['bed'], sed=f['sed'], cum=f['cum'], ice=I.last['H'])
    print(out.name, 'parity', same, {n: round(e['lowest_rock'], 1) for n, e in ends.items()})


if __name__ == '__main__':
    main(*sys.argv[1:])
