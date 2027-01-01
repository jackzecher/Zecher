// Refine passive integration on fixed, accepted glacier fluxes. No interpolation
// of directed edges, no recalculation of the G13 thickness solution.
static int split_step(int N,double area,const int* ids,const std::vector<Cell>& x,
      const std::vector<V>& q,Mass* state,Trend& stats,bool reverse,
      const double* prior,const double* base,int pieces) {
    if(pieces<=0)return -30;
    if(pieces==1)return transport(N,area,ids,x,q,state,stats,reverse);
    std::vector<Cell> part(x);
    std::vector<V> add(q);
    const double frac=1./pieces;
    for(size_t i=0;i<x.size();i++){
        for(int j=0;j<part[i].n;j++)part[i].edge[j].flux*=frac;
        part[i].released*=frac;
        part[i].melt*=frac;
        part[i].front*=frac;
        for(double& v:add[i])v*=frac;
    }
    for(int k=1;k<=pieces;k++){
        double f=double(k)/pieces;
        for(size_t i=0;i<x.size();i++){
            part[i].liquid=(1.-f)*prior[i]+f*x[i].liquid;
            part[i].surface=base[ids[i]]+.5*part[i].liquid;
        }
        int status=transport(N,area,ids,part,add,state,stats,reverse);
        if(status<0)return status;
    }
    return 0;
}

// A constant-volume, cleanly replenished reservoir and a completely dry exit.
// Label 0 starts uniform and is continually supplied. Label 1 starts as a
// passive pulse and must wash out exponentially in the continuous limit.
extern "C" int test_split(int pieces,double* out){
    int ids[]={0,1};
    double h[]={1.,0.},base[]={2.,0.};
    std::vector<Cell> x(2);
    x[0].liquid=1.;
    x[0].surface=2.5;
    if(!connect(x,0,1,5.))return -31;
    std::vector<V> q(2);
    q[0][0]=5.;
    for(int rev=0;rev<=1;rev++){
        std::vector<Mass> ledger(2*nf);
        ledger[0].kept=ledger[2].kept=1.;
        Trend stats;
        int code=split_step(2,1.,ids,x,q,ledger.data(),stats,rev,h,base,pieces);
        if(code<0)return code;
        for(int i=0;i<2;i++){
            out[4*rev+2*i]=ledger[2*i].kept;
            out[4*rev+2*i+1]=ledger[2*i+1].dry;
        }
    }
    return 0;
}
