"""Exact one-reach exposure and reburial with equal mean external supply.

This is the continuous constitutive law, including the inherited deposition
coefficient. Neither a C++ build nor a time discretization is required.
"""
from math import exp, expm1, log
import json

A, T, L = 18000., 25000., 120.
q, qc, m = 200000., 1.e6, .5
Ks, Kr, Kt = 9.6e-6, 2.e-7, 4.e-6
P, B = q**m*(-expm1(-q/qc))/L, Kt*q
H0, S0 = 7., .32


def tau(K):
    return (1./K+A/B)/P


def history(rates):
    """Integrate a fixed-grade outlet at 0 m, allowing bedrock to be re-covered."""
    h,s,rock,out = H0,S0,0.,0.
    step = T/len(rates)
    phases = []
    for i,supply in enumerate(rates):
        base = supply/(P*B)
        end = base+(h-base)*exp(-step/tau(Ks))
        onset = None
        if h-end>s:
            crossing = tau(Ks)*log((h-base)/(h-s-base))
            assert 0.<=crossing<step
            onset = i*step+crossing
            end = base+(h-s-base)*exp(-(step-crossing)/tau(Kr))
            rock += h-s-end
        d = h-end
        s = max(0.,s-d)
        h = end
        flux = supply+A*d/step
        assert flux>=0. and h>0. and abs((H0-S0)-(h-s)-rock)<1.e-12
        out += flux*step
        phases.append(dict(input_m3yr=supply,mean_out_m3yr=flux,
            onset_year=onset,end_m=h,cover_m=s,rock_loss_m=rock))
    misfit = (h-H0)*A+out-sum(rates)*step
    assert abs(misfit)<1.e-7
    return dict(phases=phases,mass_error_m3=misfit)


def test():
    data = dict(constant=history([4.]),clear_first=history([0.,8.]),pulse_first=history([8.,0.]))
    assert data['constant']['phases'][-1]['rock_loss_m']==0.
    assert data['pulse_first']['phases'][-1]['rock_loss_m']==0.
    end = data['clear_first']['phases'][-1]
    assert end['rock_loss_m']>.003 and end['cover_m']>S0 and end['end_m']>H0
    return data


if __name__=='__main__':
    print(json.dumps(test(),allow_nan=False,indent=1))

