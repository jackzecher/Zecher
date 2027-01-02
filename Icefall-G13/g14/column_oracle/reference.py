"""Dense sediment-flux oracle independent of a tree sweep or layer iteration."""
from decimal import Decimal as D, localcontext
from itertools import product
import json
from cases import frozen, digest

ZERO,ONE = D(0),D(1)
PRECISION = 60
TOL = D('1e-35')


def dot(row,outflux):
    return row[-1]+sum((v*f for v,f in zip(row,outflux)),ZERO)


def simultaneous(equations):
    """Gaussian elimination with row pivoting for an augmented [M, constant]."""
    a = [list(row) for row in equations]
    n = len(a)
    for i in range(n):
        j = max(range(i,n),key=lambda k:abs(a[k][i]))
        a[i],a[j] = a[j],a[i]
        if not a[i][i]:
            raise ArithmeticError('singular label system')
        for t in range(i+1,n):
            if a[t][i]:
                ratio = a[t][i]/a[i][i]
                for k in range(i+1,n+1):
                    a[t][k] -= ratio*a[i][k]
    f = [ZERO]*n
    for i in reversed(range(n)):
        f[i] = (-a[i][-1]-sum((a[i][k]*f[k] for k in range(i+1,n)),ZERO))/a[i][i]
    return f


def solve(case,precision=PRECISION):
    with localcontext() as ctx:
        ctx.prec = precision
        return enumerate_all(case)


def enumerate_all(case):
    n = case['n']
    r = case['receiver']
    H,A,L,q,U,S,ks,kr,qc = [[D(v) for v in case[k]] for k in
        ('initial','area','length','q','supply','cover','Ks','Kr','qc')]
    T,Kt = D(case['dt']),D(case['Kt'])
    assert case['m']==.5
    P = [q[i].sqrt()*(ONE-(-q[i]/qc[i]).exp())/L[i] for i in range(n)]
    B = [Kt*v for v in q]
    drop = [H[i]-H[r[i]] for i in range(n)]
    # D_i(f) = T/A_i [f_i - external_i - sum_direct_donors f_j].
    # Row n fixes the outlet cut to zero. Last coordinate is affine constant.
    depth = [[ZERO]*(n+1) for _ in range(n+1)]
    donors = [[j for j in range(n) if r[j]==i] for i in range(n+1)]
    for i in range(n):
        depth[i][i] = T/A[i]
        depth[i][n] = -U[i]*T/A[i]
        for j in donors[i]:
            depth[i][j] = -T/A[i]
    # L and R use the shared-power equation. Z directly sets outflux to zero.
    rows = []
    for i in range(n):
        options = []
        for k in (ks[i],kr[i]):
            row = [(P[i]+ONE/(T*k))*v-P[i]*w
                   for v,w in zip(depth[i],depth[r[i]])]
            row[i] += ONE/B[i]
            row[n] += S[i]*(ONE/ks[i]-ONE/k)/T-P[i]*drop[i]
            options.append(row)
        row = [ZERO]*(n+1)
        row[i] = ONE
        rows.append(options+[row])
    valid = []
    for labels in product(range(3),repeat=n):
        f = simultaneous([rows[i][label] for i,label in enumerate(labels)])
        if any(f[i]*T/A[i]<-TOL for i in range(n)):
            continue
        d = [dot(row,f) for row in depth]
        if any((label==0 and d[i]>S[i]+TOL) or (label==1 and d[i]<S[i]-TOL)
               for i,label in enumerate(labels)):
            continue
        remaining = [max(S[i]-d[i],ZERO) for i in range(n)]
        power_defect = []
        exposure = []
        for i in range(n):
            incoming = U[i]+sum((f[j] for j in donors[i]),ZERO)
            assert abs(d[i]-(f[i]-incoming)*T/A[i])<TOL
            loss = min(d[i],S[i])/ks[i]+max(d[i]-S[i],ZERO)/kr[i]
            end_drop = (H[i]-d[i])-(H[r[i]]-d[r[i]])
            residual = loss/T+f[i]/B[i]-P[i]*end_drop
            K = ks[i] if d[i]<=S[i] else kr[i]
            scale = P[i]+(ONE/K+A[i]/B[i])/T
            norm = residual/scale
            f_depth = f[i]*T/A[i]
            if abs(min(f_depth,norm))>TOL:
                break
            power_defect.append(abs(min(f_depth,norm)))
            exposure.append('Z' if norm>TOL else 'R' if d[i]>S[i]+TOL else 'L')
        else:
            export = T*sum((f[i] for i in donors[n]),ZERO)
            expected = sum((A[i]*d[i]+U[i]*T for i in range(n)),ZERO)
            assert abs(export-expected)<TOL
            valid.append((d[:-1],f,remaining,export,''.join(exposure),max(power_defect)))
    if not valid:
        raise AssertionError((case['name'],'no admissible policy'))
    d,f,s,export,mask,defect = valid[0]
    for other in valid[1:]:
        assert abs(other[3]-export)<TOL
        for a,b in zip((d,f,s),other[:3]):
            assert max(abs(x-y) for x,y in zip(a,b))<TOL
    return dict(name=case['name'],mask=mask,admissible=len(valid),examined=3**n,
        cut_m=list(map(float,d)),flux_m3yr=list(map(float,f)),sed_m=list(map(float,s)),
        export_m3=float(export),max_normalized_defect_m=float(defect))


def run():
    inputs = frozen()
    rows = [solve(x) for x in inputs]
    assert abs(rows[0]['cut_m'][0]-.23)<1.e-14
    checks = []
    for i in (0,1,2,5,24,41,62,74):
        more = solve(inputs[i],90)
        for k in ('mask','cut_m','flux_m3yr','sed_m','export_m3'):
            a,b = more[k],rows[i][k]
            if isinstance(a,list):
                assert max(abs(u-v) for u,v in zip(a,b))<1.e-30
            else:
                assert a==b
        checks.append(more['name'])
    return dict(panel_sha256=digest(inputs),decimal_digits=PRECISION,checked_at_90=checks,
                trees=len(inputs),reaches=sum(x['n'] for x in inputs),
                policies=sum(x['examined'] for x in rows),
                max_normalized_defect_m=max(x['max_normalized_defect_m'] for x in rows),
                solutions=rows)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    print(json.dumps(run(),allow_nan=False,indent=1))

