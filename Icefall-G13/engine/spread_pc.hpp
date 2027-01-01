// Conservative implicit shore solver. Same active set, mobilities, sediment
// supply limit and absolute per-area residual as land.cpp. The only change is
// the SPD linear solver and checking its true residual before committing.
// Compact modified incomplete LDL^T. Dropped off-diagonal fill is lumped
// onto the diagonal inside the preconditioner only. This preserves the
// constant mode of the original area-plus-diffusion matrix at omega=1.
struct PCFactor{
    struct Edge {I j; D a;};
    vector<I> rows;
    vector<D> d;
    vector<Edge> e;
    PCFactor(I n,const vector<I>&q,const vector<I>&J,const vector<D>&C,const vector<D>&dg,D omega):
              rows(n+1),d(dg){
        e.reserve(C.size()/2);
        for(I i=0;i<n;i++){
            for(I k=q[i];k<q[i+1];k++)if(J[k]>i)e.push_back({J[k],C[k]});
            rows[i+1]=e.size();
        }
        for(I i=0;i<n;i++){
            const D inv=1./d[i];
            // Scale the current row entries only after all pairs are handled.
            for(I a=rows[i];a<rows[i+1];a++){
                I j=e[a].j;
                D w=e[a].a*inv;
                d[j]-=w*e[a].a;
                for(I b=a+1;b<rows[i+1];b++){
                    I k=e[b].j,lo=min(j,k),hi=max(j,k);
                    D v=w*e[b].a;
                    I r=rows[lo];
                    while(r<rows[lo+1]&&e[r].j!=hi)r++;
                    if(r<rows[lo+1])e[r].a+=v;
                    else {d[j]-=omega*v;d[k]-=omega*v;}
                }
                e[a].a=w;
            }
            d[i]=inv;
        }
    }
    inline void solve(const vector<D>&r,vector<D>&z)const{
        z=r;const I n=d.size();
        for(I i=0;i<n;i++){
            D t=z[i];
            for(I k=rows[i];k<rows[i+1];k++)z[e[k].j]+=t*e[k].a;
            z[i]=t*d[i];
        }
        for(I i=n-1;i>=0;i--){
            D t=z[i];
            for(I k=rows[i];k<rows[i+1];k++)t+=z[e[k].j]*e[k].a;
            z[i]=t;
        }
    }
};

X int spread_pc(I N,const I*p,const I*nb,const D*L,const D*fw,const D*A,
                const D*mob,const D*pot,D dt,int it,D*bed,D*sed,D relax,D*report){
    // report[0..7] = active nodes, directed couplings, tied unequal faces,
    // true worst residual m, original tolerance m, cap reached, initial residual, iterations.
    const D tol=min(.015,max(.004,.004*dt/200));
    for(I i=0;i<8;i++)report[i]=0.;
    report[4]=tol;
    vector<I> id(N,-1),on;
    for(I i=0;i<N;i++)if(mob[i]>.03&&mob[i]*dt>.05*A[i]&&sed[i]>1e-4){
        if(id[i]<0){id[i]=on.size();on.push_back(i);}
        for(I k=p[i];k<p[i+1];k++){I j=nb[k];if(id[j]<0){id[j]=on.size();on.push_back(j);}}
    }
    I n=on.size();
    if(!n)return 0;
    vector<I> q(n+1,0),J;vector<D> C,dg(n),inv(n),rhs(n);
    C.reserve(n*6);J.reserve(n*6);
    I tie=0;
    for(I a=0;a<n;a++){
        I i=on[a];D s=0;
        for(I k=p[i];k<p[i+1];k++){
            I j=nb[k];
            if(id[j]<0)continue;
            D li=bed[i]+pot[i],lj=bed[j]+pot[j];
            // An exact tie used to select the other endpoint on both visits.
            // Project that ambiguous face onto the symmetric mean of the two rates.
            const auto mobility=[&](I d){return mob[d]<=0||sed[d]<=1e-4?0.:mob[d]*min(1.,sed[d]/.5);};
            D m;
            if(li==lj){
                D u=mobility(i),v=mobility(j);
                tie+=u!=v&&j>i;
                m=.5*(u+v);
            }else m=mobility(li>lj?i:j);
            if(m<=0)continue;
            D c=m*fw[k]/L[k]*dt;
            J.push_back(id[j]);C.push_back(c);s+=c;
        }
        q[a+1]=J.size();dg[a]=A[i]+s;
        inv[a]=1./A[i];rhs[a]=A[i]*(bed[i]+pot[i]);
    }
    report[0]=n;report[1]=C.size();report[2]=tie;
    vector<D> y(n),r(n),z(n),w(n),t(n);
    for(I a=0;a<n;a++)y[a]=bed[on[a]]+pot[on[a]];
    auto mul=[&](const vector<D>&x,vector<D>&o){
        for(I a=0;a<n;a++){D v=dg[a]*x[a];for(I k=q[a];k<q[a+1];k++)v-=C[k]*x[J[k]];o[a]=v;}
    };
    auto residual=[&](){
        mul(y,t);D worst=0;
        for(I a=0;a<n;a++){r[a]=rhs[a]-t[a];worst=max(worst,fabs(r[a])*inv[a]);}
        return worst;
    };
    D err=residual();I k_=0;report[6]=err;
    if(err>=tol){
        PCFactor pc(n,q,J,C,dg,relax);
        D rz=0; bool restart=true;
        while(k_<it&&err>=tol){
            pc.solve(r,z);
            D r2=0;for(I i=0;i<n;i++)r2+=r[i]*z[i];
            if(restart)w=z;
            else{D b=r2/rz;for(I i=0;i<n;i++)w[i]=z[i]+b*w[i];}
            restart=false;rz=r2;
            mul(w,t);D wt=0;for(I i=0;i<n;i++)wt+=w[i]*t[i];
            if(!(wt>0&&rz>0&&std::isfinite(wt)&&std::isfinite(rz))){report[3]=residual();report[7]=k_;return -2;}
            D al=rz/wt;
            err=0;
            for(I i=0;i<n;i++){y[i]+=al*w[i];r[i]-=al*t[i];err=max(err,fabs(r[i])*inv[i]);}
            k_++;
            if(err<tol){err=residual();restart=true;}
        }
    }
    report[3]=err=residual();report[5]=k_>=it;report[7]=k_;
    if(!(err<tol))return -1;
    vector<D> o(n,0),dv(n,0);
    for(I a=0;a<n;a++)for(I k=q[a];k<q[a+1];k++){
        D g=y[a]-y[J[k]];if(g>0)o[a]+=C[k]*g;
    }
    vector<I> od(n);for(I a=0;a<n;a++)od[a]=a;
    std::sort(od.begin(),od.end(),[&](I u,I v){return y[u]>y[v]||(y[u]==y[v]&&u<v);});
    for(I a:od){
        if(o[a]<=0)continue;
        D have=max(0.,sed[on[a]]*A[on[a]]+dv[a])*.999,f=o[a]>have?have/o[a]:1;
        for(I k=q[a];k<q[a+1];k++){
            D g=y[a]-y[J[k]];
            if(g>0){D v=C[k]*g*f;dv[a]-=v;dv[J[k]]+=v;}
        }
    }
    for(I a=0;a<n;a++){I i=on[a];bed[i]+=dv[a]/A[i];sed[i]=max(0.,sed[i]+dv[a]/A[i]);}
    return k_;
}
