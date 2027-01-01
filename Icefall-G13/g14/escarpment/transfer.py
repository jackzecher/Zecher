"""Transfer checks against measured crystalline-rock properties, without fitting.

Lee et al. 2019, Tables 1–3 and direct-shear discussion. DOI
10.9720/kseg.2019.4.565. Røtinga joint bearings from E39 report, page 89.
No generalization to distribution or persistence on G13.
"""
import json
from math import tan, radians, cos, degrees, atan
import numpy as np
from census import options, SEEDS, G
from mechanics import GAMMA, resistance


def inclination(actual,phi):
    """Solve the dry unbonded threshold and compare reported inclinations."""
    lo,hi = 0.,89.
    for _ in range(60):
        angle = (lo+hi)/2
        fs,_ = resistance(1.,1.,tan(radians(angle)),phi,0.)
        if fs>1.:
            lo=angle
        else:
            hi=angle
    return np.round(.5*(lo+hi)-np.asarray(actual),4).tolist()


def anchors():
    # One gneiss type, three tilt specimen medians. The reported direct
    # angle differs by 0.1 degree between text and Table 3.
    tilt = [23.4,31.,29.4]
    return dict(unit_weight_relative_error=round(GAMMA/(2700.*G)-1.,6),
                predicted_minus_tilt_deg={str(p):inclination(tilt,p) for p in [29.8,29.9,35.]},
                predicted_minus_pull_deg=inclination([28.4],29.9),
                measured_orthogonal_pair_apparent_deg=round(degrees(atan(
                    tan(radians(82.5))*cos(radians(300.-30.)))),5))


def measure(out,seed):
    tag = f"{seed}-original"
    data = np.load(out/f"blocks-{tag}-long.npy",allow_pickle=False)
    data = data[data[:,6]==0]
    area, length, d = data[:,1],data[:,2],data[:,3]
    pressure = GAMMA*area/(length*np.hypot(1.,d))*1.e-6
    in_range = (pressure>=.3)&(pressure<=2.5)
    shots = json.loads((out/f"traces-{tag}.json").read_text())
    donors = [int(q["node"]) for q in shots if q["geometry"]=="long" and not q["limit"]
              and min(q["q_in"],q["q_out"])>=.03]
    supplied = np.isin(data[:,0],donors)
    result = {}
    for label,select in [("all",np.ones(len(data),bool)),("donors",supplied)]:
        def counts(k):
            return dict(total=int(k.sum()),in_range=int((k&in_range).sum()))
        record = dict(geometric=counts(select),pressure_mpa=np.percentile(
            pressure[select],[0,25,50,75,100]).tolist() if select.any() else [])
        for phi,c in [(23.4,0.),(25.,0.),(29.8,0.),(29.9,0.),(31.,0.),(35.,5000.)]:
            fs = (tan(radians(phi))+c*1.e-6/pressure)/d
            record[f"phi_{phi}_c_{c}"] = counts(select & (fs<1.))
        result[label] = record
    return result


if __name__=="__main__":
    args = options()
    if args.supply:
        raise ValueError("transfer test uses original archive")
    result = {"anchors":anchors()}
    for seed in SEEDS if args.seed is None else [args.seed]:
        result[str(seed)] = measure(args.out,seed)
    (args.out/"transfer.json").write_text(json.dumps(result,allow_nan=False,indent=2)+"\n")
