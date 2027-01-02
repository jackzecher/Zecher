// Read-only observer. No knowledge of a target, partition or gauge.
struct EventTape {
    enum Field {
        Count,Water,Fine,Coarse,PairVolume,GroupVolume,Admission,Export,
        Advection,Stabilization,Defect,InitiallyClosed,FinallyClosed,BothClosed,
        DryCount,DryWater,DryFine,DryCoarse,DryPair,DryGroup,DryAdmission,
        DryAdvection,DryStabilization,Over5cm,DropVolume,DistanceVolume,Size
    };
    double* out{};
    Real* first{};
    int faces{},stride{},at{};
    // Final solver iteration for each possible simultaneous flux.
    vector<array<double,2>> terms;
    void tick(Real* edges,int k){
        first=edges;
        if(out)at=k/stride;
    }
    void expression(int i,double dt,double u,double c,double A,double B){
        if(out)terms[i]={dt*u*(u>0.?A:B),.5*dt*c*(A-B)};
    }
    void watch(int kind,const Real* row,bool reverse,Real v,Real sand,Real granules,
               double adv=0.,double jump=0.,bool before=false,bool after=false,
               const Cell* receive=nullptr,int a=0,int b=0,double length=0.){
        if(!out||v<=0.)return;
        int i=int((row-first)/nLedger);
        double* slot=out+Size*(2*(at*faces+i)+int(reverse));
        slot[Count]++;
        slot[Water]+=double(v);
        slot[Fine]+=double(sand);
        slot[Coarse]+=double(granules);
        slot[PairVolume+kind]+=double(v);
        if(kind==1){
            double sign=reverse?-1.:1.;
            adv=sign*terms[i][0];
            jump=sign*terms[i][1];
        }
        if(kind<2){
            slot[Advection]+=adv;
            slot[Stabilization]+=jump;
            slot[Defect]+=double(abs(v-adv-jump));
            if(!before)slot[InitiallyClosed]+=double(v);
            if(!after)slot[FinallyClosed]+=double(v);
            if(!before&&!after)slot[BothClosed]+=double(v);
        }
        if(!receive)return;
        auto& floor=receive->b;
        double sill=min(floor.z[a],floor.z[b]);
        double drop=-receive->level.depth(sill);
        if(drop<=0.)return;
        double gap=(2.*floor.area/length)*(drop/(sill-floor.z[3-a-b]));
        slot[DryCount]++;
        slot[DryWater]+=double(v);
        slot[DryFine]+=double(sand);
        slot[DryCoarse]+=double(granules);
        slot[DryPair+kind]+=double(v);
        slot[DryAdvection]+=adv;
        slot[DryStabilization]+=jump;
        if(drop>.05)slot[Over5cm]+=double(v);
        slot[DropVolume]+=double(v)*drop;
        slot[DistanceVolume]+=double(v)*gap;
    }
};
static thread_local EventTape tape;
extern "C" int tape_start(int count,int n,int stride,double* out){
    if(count!=EventTape::Size)return -1;
    tape.faces=n;tape.stride=stride;tape.out=out;
    tape.terms.resize(n);
    return 0;
}
