// Read-only diagnostic callbacks injected into the arithmetic replay.
// The array is external to the solver state and the existing ledgers.
struct Trace {
    double reference{},dt{};
    enum Field { Count,Total,TotalS,TotalG,Crossed,Water,Fine,Coarse,
                 Height5,Fast,Potential,Distance,MaxFall,MaxGap,Width };
    enum Extra { Speed2,AtVolume,AtKE,Above,MaxVolume,MaxMomentum,MaxKinetic,Size };
    Real value[3*Width+Size]{};
    void speed(double u2,Real v,Real m,Real ke){
        auto a=value+3*Width;
        if(u2>a[Speed2]){
            a[Speed2]=u2;
            a[AtVolume]=v;
            a[AtKE]=ke;
        }
        if(u2>reference*reference){
            a[Above]++;
            a[MaxVolume]=max(a[MaxVolume],v);
            a[MaxMomentum]=max(a[MaxMomentum],m*std::sqrt(u2));
            a[MaxKinetic]=max(a[MaxKinetic],ke);
        }
    }
    void watch(int kind,const Floor& b,Head h,int left,int right,double length,
               Real water,Real fine,Real coarse){
        if(water<=0.)return;
        auto a=value+kind*Width;
        a[Count]++;a[Total]+=water;a[TotalS]+=fine;a[TotalG]+=coarse;
        double sill=min(b.z[left],b.z[right]);
        double drop=-h.depth(sill);
        if(drop<=0.)return;
        double difference=sill-b.z[3-left-right];
        need(difference>0.,"invalid lower corner");
        double distance=(2.*b.area/length)*(drop/difference);
        a[Crossed]++;a[Water]+=water;a[Fine]+=fine;a[Coarse]+=coarse;
        if(drop>.05)a[Height5]+=water;
        if(distance>dt*reference)a[Fast]+=water;
        a[Potential]+=water*drop;
        a[Distance]+=water*distance;
        a[MaxFall]=max(a[MaxFall],Real(drop));
        a[MaxGap]=max(a[MaxGap],Real(distance));
    }
};
static thread_local Trace observed;
extern "C" void trace_start(double speed,double dt){observed=Trace{};observed.reference=speed;observed.dt=dt;}
extern "C" int trace_copy(int n,Real *values){
    if(n!=3*Trace::Width+Trace::Size)return -1;
    for(int i=0;i<n;i++)values[i]=observed.value[i];
    return 0;
}
