"""F2: GPT's F1 length law together with the number of fractures per area from the same published fit.

Ceccato et al. 2022 (doi 10.5194/se-13-1431-2022, Fig. 6a and Table 5) fit N(longer than L) = 0.261 L^-1.88 per square metre, L in metres. G13 uses the exponent and
an assumed total of 4,200. Here both numbers of that fit are used, over G13's own range of 250 m to 12 km and its own 38.4 km square. Nothing about a finished island
enters. The first 4,200 fractures are exactly those of F1. The rest come from a separate random stream with the same rules for place, direction and bend, so every other
rock field stays as in stock. Width, strength loss and clustering are unchanged.
Run:  python fabric_abundance.py F1_BUILD NEW_BUILD        NEW_BUILD is an untouched copy of F1_BUILD
"""
import hashlib, json, sys
from pathlib import Path

SCALE, POWER, LO, HI, SIDE = .261, 1.88, 250., 12000., 38400.
PER_KM2 = 1e6 * SCALE * (LO ** -POWER - HI ** -POWER); TOTAL = round(PER_KM2 * SIDE ** 2 / 1e6)
LOOP = '        for x0,y0,L,t,b in zip(cx,cy,ln,th,bend):\n'
ADD = f'''        # F2 (g14/review): the published fit gives {PER_KM2:.2f} fractures of 250 m to 12 km per km2, {TOTAL} here. The extra ones have their own random stream.
        M={TOTAL}-N; e=np.random.default_rng([s.seed,250,{TOTAL}]); U=e.random(M); l2=(l0**(1-a)+U*(l1**(1-a)-l0**(1-a)))**(1/(1-a)); k=np.searchsorted(cdf,e.random(M)); cy,cx=np.r_[cy,(k//n+e.random(M))*dx],np.r_[cx,(k%n+e.random(M))*dx]
        ln=np.r_[ln,l2]; th=np.r_[th,s.strike+np.array([.9,-.65,.05])[e.choice(3,M,p=[.4,.35,.25])]+e.normal(0,.16,M)]; bend=np.r_[bend,e.normal(0,.10,M)]
'''


def main(f1, out):
    base = (Path(f1) / 'engine/world.py').read_text(); target = Path(out) / 'engine/world.py'
    assert base.count(LOOP) == 1 and 'a,l0,l1=2.88,250.,12000.; N=4200;' in base and target.read_text() == base, 'NEW_BUILD must be an untouched copy of F1'
    target.write_text(base.replace(LOOP, ADD + LOOP)); print(json.dumps(dict(per_km2=PER_KM2, total=TOTAL, world_sha256=hashlib.sha256(target.read_bytes()).hexdigest())))


if __name__ == '__main__':
    main(*sys.argv[1:])
