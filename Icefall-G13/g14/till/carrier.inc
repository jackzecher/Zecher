// Off-line account of accepted raster water and ice implied by a steady
// concentration on the transport graph. No changes to model state.
struct Solid {
    double incoming, outgoing, exposed, calved, stranded;
    double accepted_in, accepted_out;
};
static_assert(sizeof(Solid)==7*sizeof(double),"Unexpected observer alignment");

static __attribute__((noinline)) void observe_water(
        int k,int N,double* ledger,double source,double melt,double calve,
        double east,double west,double north,double south,double area_dt){
    ledger[k]+=source;
    ledger[k+N]+=melt;
    ledger[k+2*N]+=calve;
    ledger[k+3*N]+=(east-west+north-south)*area_dt;
    ledger[k+4*N]+=(fabs(east)+fabs(west)+fabs(north)+fabs(south))*area_dt;
}

struct Faces {
    double native_in,native_out,before_in,before_out,ungated_in,ungated_out;
    double shared_in,shared_out;
};
static_assert(sizeof(Faces)==8*sizeof(double),"Unexpected observer alignment");

extern "C" int graph_flux(
        int n,const int*p,const int*nb,const double*L,const double*fw,
        const double*xy,const double*bed,const double*H,const unsigned char*active,
        const double*vx,const double*vy,const double*before,Faces*out){
    for(int i=0;i<n;i++){
        if(!active[i])continue;
        for(int k=p[i];k<p[i+1];k++){
            int j=nb[k];
            if(!(L[k]>0.)||fw[k]<0.)return -1;
            if(fw[k]==0.)continue;
            double x=xy[2*j]-xy[2*i],y=xy[2*j+1]-xy[2*i+1];
            double u=(vx[i]*x+vy[i]*y)/L[k];
            double v=active[j]?(vx[j]*x+vy[j]*y)/L[k]:0.;
            double a=H[i],b=active[j]?H[j]:0.;
            // For the shared reconstruction, adjacent cells give the
            // two opposite faces the same flux. No dry donor can send.
            double common=.5*(u*a+v*b)*fw[k];
            if(common>0.){
                out[i].shared_out+=common;
                out[j].shared_in+=common;
            }
            if(u<=0.)continue;
            double q=u*fw[k]*a;
            out[i].ungated_out+=q;
            out[j].ungated_in+=q;
            if(before[i]+a>before[j]+b){
                out[i].before_out+=q;
                out[j].before_in+=q;
            }
            if(bed[i]+a>bed[j]+b){
                out[i].native_out+=q;
                out[j].native_in+=q;
            }
        }
    }
    return 0;
}


static __attribute__((noinline)) void sensor_face(Solid* s,int i,int j,double flux,double h){
    double q=flux*h;
    s[i].accepted_out+=q;
    s[j].accepted_in+=q;
}
static __attribute__((noinline)) void sensor_out(Solid* s,int i,double via,double rate,double emerged){
    s[i].calved+=via*rate;
    s[i].exposed+=emerged;
}
static __attribute__((noinline)) void sensor_in(Solid* s,int i,int j,double volume,bool lost){
    s[j].incoming+=volume;
    s[i].outgoing+=volume;
    if(lost)s[j].stranded+=volume;
}
