"""Check whether storm-internal persistence explains a monthly vs daily mismatch.

Use the same storm calendar, temperature and directional fields in each
pair. Change only the distribution of positive amounts and its memory.
"""
from pathlib import Path
import argparse,json
import numpy as np
from scipy.special import ndtri,gammainc,gammaincinv
from weather import MONTH,DAYS,WET,MM,P90,P10,AVG,weather,parameters,audit

# Milford Sound HIRDS estimates in the NIWA Southland report table 11
# (rolling depths, durations 24, 48, 72 hours; ARI in years).
ARI=np.array([2.,5.,10.,20.,50.])
REFERENCE=np.array([[326.5,389.6,437.9,489.9,566.4],
                    [421.5,502.9,565.3,632.4,731.1],
                    [489.4,583.9,656.3,734.2,848.9]])
def shape(rho):
    if not 0.<=rho<1:raise ValueError('amount memory')
    # The within-month transition is homogeneous. A new spell starts
    # independently. Amplitude covariance at lag k is present only for
    # wet sequences continuing through all k steps.
    phi,_,old,_=parameters()
    p=WET/DAYS
    k=np.arange(1,31)
    pairs=2*np.maximum(0,DAYS[:,None]-k)
    vc=p*(1.-p)*(DAYS+(pairs*phi**k).sum(axis=1))
    residual=(((P90-P10)/(2*ndtri(.9)*AVG))*MM)**2-vc*(MM/WET)**2
    within=p+phi*(1.-p)
    dispersion=p*(DAYS+(pairs*(rho*within[:,None])**k).sum(axis=1))
    return float((dispersion*(MM/WET-1.)**2).sum()/residual.sum())

def persist(seq,rho,seed):
    # First day and later innovations use the source's wet-day rank.
    # An independent beta draw divides the past gamma variable.
    if rho==0.:return seq.copy()
    a=shape(rho)
    out=seq.copy()
    _,_,old,sc=parameters()
    ix=np.flatnonzero(seq[:,2]>0)
    begin=np.r_[True,np.diff(ix)!=1]
    months=seq[ix,0].astype(int)-1
    prev=(seq[ix,2]*MM.sum()-1.)/sc[months]
    if np.any(prev<0):raise ValueError('negative wet-day excess')
    u=gammainc(old,prev)
    if np.any(u>=1.):raise ValueError('unresolved upper tail')
    x=gammaincinv(a*np.where(begin,1.,1.-rho),u)
    b=np.random.default_rng([seed,43461]).beta(a*rho,a*(1.-rho),size=len(x))
    for k in range(1,len(x)):
        if not begin[k]:
            x[k]+=b[k]*x[k-1]
    out[ix,2]=(1.+x*(MM[months]/WET[months]-1.)/a)/MM.sum()
    if not np.isfinite(out).all():raise ValueError('nonfinite weather')
    return out

def peaks(seq):
    p=seq[:,2]*MM.sum()
    values=[]
    for duration in (1,2,3):
        # Match by ending day, including runs across calendar boundaries.
        depth=np.convolve(p,np.ones(duration),mode='full')[:len(p)]
        values.append(np.percentile(depth.reshape(-1,365).max(axis=1),100.*(1.-1./ARI)))
    return np.array(values)

def evaluate(seq):
    table=peaks(seq)
    check=audit(seq)
    monthly=np.array(check['monthly_deciles'])/check['monthly_mean']
    dec=np.array([P10/AVG,P90/AVG])
    return dict(annual_max_mm=table.round(2).tolist(),
                mean_abs_relative_error_by_duration=(abs(table/REFERENCE-1.).mean(axis=1)).tolist(),
                rel_monthly_decile_RMSE=float(np.sqrt(np.mean((monthly-dec)**2))),
                weather=check)

def experiment(years=2000):
    seq=weather(years,20270102)
    trial=weather(5,20270101)
    data=dict(ari=ARI.tolist(),mm=REFERENCE.tolist(),cases={})
    for rho in [0.,.25,.50,.75]:
        q=persist(seq,rho,20270102)
        r=persist(trial,rho,20270101)
        np.testing.assert_array_equal(r[:,[0,1,3]],trial[:,[0,1,3]])
        np.testing.assert_array_equal(q[:,2]>0,seq[:,2]>0)
        data['cases'][str(rho)]=dict(shape=shape(rho),reference_run=evaluate(q),island_forcing=audit(r))
    return data

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--years',type=int,default=2000)
    a=arg.parse_args()
    np.testing.assert_allclose(shape(0.),parameters()[2],atol=1.e-12,rtol=0)
    print(json.dumps(experiment(a.years),indent=1,allow_nan=False))
