// C1. Feed this header the unchanged G13 PCFactor and numeric types.
// Preserve the G13 support for the comparison, one symmetric CSR per Newton step.
struct ShorePair {
    I a,b;
    D forward,backward;
    D rate(D h) const {return h>0 ? forward : h<0 ? backward : .5*(forward+backward);}
};

struct ShorePotential {
    I n;
    vector<D> area,opening;
    vector<ShorePair> pairs;

    D residual(const vector<D>&y, vector<D>&r) const {
        for(I i=0;i<n;i++)r[i]=area[i]*(opening[i]-y[i]);
        for(const auto &e:pairs){
            D g=y[e.a]-y[e.b],v=e.rate(g)*g;
            r[e.a]-=v;r[e.b]+=v;
        }
        D worst=0;
        for(I i=0;i<n;i++){
            if(!std::isfinite(r[i]))return INFINITY;
            worst=max(worst,std::abs(r[i])/area[i]);
        }
        return worst;
    }

    long double derivative(const vector<D>&y,const vector<D>&z,D step) const {
        long double value=0;
        for(I i=0;i<n;i++)value+=(long double)area[i]*z[i]*((y[i]-opening[i])+step*z[i]);
        for(const auto &e:pairs){
            D dz=z[e.a]-z[e.b], g=(y[e.a]-y[e.b])+step*dz;
            value+=(long double)e.rate(g)*g*dz;
        }
        return value;
    }

    long double cost(const vector<D>&y) const {
        long double value=0;
        for(I i=0;i<n;i++){
            D dy=y[i]-opening[i];value+=(long double)area[i]*dy*dy;
        }
        for(const auto &e:pairs){
            D g=y[e.a]-y[e.b];value+=(long double)e.rate(g)*g*g;
        }
        return value*.5;
    }

    // Solve in changes to the current iterate. A frozen sign pattern is
    // insufficient for acceptance. Recompute the nonlinear residual every time.
    I solve(vector<D>&y,D tol,I limit,D omega,I& outer) const {
        I it=0;
        vector<I> q(n+1,0);
        for(const auto &e:pairs){q[e.a+1]++;q[e.b+1]++;}
        for(I i=0;i<n;i++)q[i+1]+=q[i];
        vector<I> J(q.back()),lo,hi,cursor=q;
        vector<D> C(q.back()),r(n),dg(n),dir(n),u(n),z(n),t(n);
        for(const auto &e:pairs){
            I i=cursor[e.a]++,j=cursor[e.b]++;
            J[i]=e.b;J[j]=e.a;lo.push_back(i);hi.push_back(j);
        }
        for(outer=0;outer<60;outer++){
            D err=residual(y,r);
            if(err<=tol)return it;
            if(!std::isfinite(err))return -4;
            dg=area;
            for(size_t k=0;k<pairs.size();k++){
                const auto &e=pairs[k];
                D c=e.rate(y[e.a]-y[e.b]);
                C[lo[k]]=C[hi[k]]=c;dg[e.a]+=c;dg[e.b]+=c;
            }
            PCFactor pc(n,q,J,C,dg,omega);
            std::fill(dir.begin(),dir.end(),0.);
            D prev=0;
            const D goal=max(tol*.125,min(.001*err,1e-3));
            I k=0;
            while(true){
                if(++it>limit)return -1;
                pc.solve(r,z);
                D rz=0;
                for(I i=0;i<n;i++)rz+=r[i]*z[i];
                if(!k)u=z;
                else for(I i=0;i<n;i++)u[i]=z[i]+(rz/prev)*u[i];
                prev=rz;k++;
                for(I i=0;i<n;i++)t[i]=area[i]*u[i];
                for(size_t j=0;j<pairs.size();j++){
                    const auto &e=pairs[j];
                    D f=C[lo[j]]*(u[e.a]-u[e.b]);
                    t[e.a]+=f;t[e.b]-=f;
                }
                D ut=0;
                for(I i=0;i<n;i++)ut+=u[i]*t[i];
                if(!(ut>0&&rz>0&&std::isfinite(ut)&&std::isfinite(rz)))return -2;
                D step=rz/ut;D worst=0;
                for(I i=0;i<n;i++){
                    dir[i]+=step*u[i];r[i]-=step*t[i];
                    worst=max(worst,std::abs(r[i])/area[i]);
                }
                if(worst<=goal)break;
            }
            long double d0=derivative(y,dir,0.);
            if(!(d0<0.))return -3;
            D step=1.;
            // If the directional gradient reverses before the unrestricted
            // update, minimize the actual convex piecewise-quadratic along it.
            if(derivative(y,dir,1.)>-.00001L*d0){
                D left=0.,right=1.;
                for(I l=0;l<28;l++){
                    D m=.5*(left+right);
                    if(derivative(y,dir,m)>0)right=m;else left=m;
                }
                step=left;
            }
            if(step<=0)return -5;
            for(I i=0;i<n;i++)y[i]+=step*dir[i];
        }
        return -6;
    }
};

X int spread_c1(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,
                const D*mob,const D*pot,D dt,int it,D*bed,D*sed,D relax,D*report,
                D tol,int lagged,D*detail,D*solved){
    // detail = Newton steps, constrained nodes and area, three costs,
    //          committed residual, sediment imbalance, sign changes, cap discrepancy.
    std::fill(report,report+8,0.);std::fill(detail,detail+10,0.);
    report[4]=tol;
    if(!(dt>0&&tol>0))return -7;
    vector<I> id(N,-1),on;
    for(I i=0;i<N;i++){
        if(solved)solved[i]=bed[i]+pot[i];
        if(mob[i]>.03&&mob[i]*dt>.05*A[i]&&sed[i]>1e-4){
            if(id[i]<0){id[i]=on.size();on.push_back(i);}
            for(I k=p[i];k<p[i+1];k++){
                I j=nb[k];if(id[j]<0){id[j]=on.size();on.push_back(j);}
            }
        }
    }
    I n=on.size();report[0]=n;
    if(n==0)return 0;
    ShorePotential f;f.n=n;
    for(I i:on){
        if(!(A[i]>0))return -8;
        f.area.push_back(A[i]);f.opening.push_back(bed[i]+pot[i]);
    }
    const auto m=[&](I i){return mob[i]<=0.||sed[i]<=1e-4?0.:mob[i]*min(1.,sed[i]/.5);};
    for(I a=0;a<n;a++){
        I i=on[a];
        for(I k=p[i];k<p[i+1];k++){
            I j=nb[k],b=id[j];if(b<0||j<=i)continue;
            D u=m(i),v=m(j);
            if(u<=0&&v<=0)continue;
            D h=f.opening[a]-f.opening[b];
            if(h==0&&u!=v)report[2]++;
            if(lagged){D c=h>0?u:h<0?v:.5*(u+v);u=v=c;}
            f.pairs.push_back({a,b,u*fw[k]/L[k]*dt,v*fw[k]/L[k]*dt});
        }
    }
    report[1]=2*f.pairs.size();
    vector<D> y=f.opening,r(n),dV(n),out(n);I outer=0;
    report[6]=f.residual(y,r);detail[3]=f.cost(y);
    I count=f.solve(y,tol,it,relax,outer);detail[0]=outer;
    report[7]=count;report[5]=count==-1;report[3]=f.residual(y,r);
    if(count<0)return count;
    if(!(report[3]<=tol))return -9;
    detail[4]=f.cost(y);
    if(detail[4]>detail[3]+1.e-10*max(1.,detail[3]))return -10;

    // Apply the original 99.9% cap in descending potential order.
    vector<vector<std::pair<I,D>>> flow(n);
    for(const auto &e:f.pairs){
        I a=e.a,b=e.b;
        D dh=y[a]-y[b];
        if(dh*(f.opening[a]-f.opening[b])<0.)detail[8]++;
        D q=e.rate(dh)*dh;
        if(q<0.){std::swap(a,b);q=-q;}
        if(q>0){out[a]+=q;flow[a].push_back({b,q});}
    }
    vector<I> rank(n);
    for(I a=0;a<n;a++)rank[a]=a;
    std::sort(rank.begin(),rank.end(),[&](I a,I b){return y[a]>y[b]||(y[a]==y[b]&&a<b);});
    for(I a:rank){
        if(out[a]<=0.)continue;
        I i=on[a];
        D have=.999*max(0.,A[i]*sed[i]+dV[a]),scale=min(1.,have/out[a]);
        if(scale<1.){detail[1]++;detail[2]+=A[i];}
        for(const auto &e:flow[a]){
            D q=scale*e.second;dV[a]-=q;dV[e.first]+=q;
        }
    }
    for(I a=0;a<n;a++){
        I i=on[a];D d=dV[a]/A[i];
        if(solved)solved[i]=y[a];
        bed[i]+=d;sed[i]=max(0.,sed[i]+d);
        detail[7]+=dV[a];
        detail[9]=max(detail[9],std::abs(bed[i]+pot[i]-y[a]));
        y[a]=bed[i]+pot[i];
    }
    detail[5]=f.cost(y);detail[6]=f.residual(y,r);
    return count;
}
