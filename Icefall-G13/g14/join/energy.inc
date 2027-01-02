// Passive observation inside namespace join. The drive never reads these values.
enum WorkFields {
    At,Period,Step,Duration,Measured,GeometryNew,GeometryRest,VelocityCost,InputLost,
    BedDrag,HeadJump,WaterMix,Diffusion,InverseWork,Closure,NewCells,PriorVolume,
    LargestGeo,TriangleIndex,NewArea,SpeedReach,Fastest,Deepest,
    PositiveNode,PositiveDepth,FirstMm,DepthMm,WorkSize
};
struct PastNode {R head,h,v;Vec u;};
struct PastCell {R potential;R corner[3];};
static thread_local R* records;
static thread_local const double* nearest;
extern "C" int observe(R* result,const double* distances){
    records=result;nearest=distances;
    return WorkSize;
}
struct Observer {
    vector<PastNode> old;
    vector<PastCell> before;
    R jump,mix,visc,drag,source;
    R upper,reach=0.,speed=0.,depth=0.;
    explicit Observer(const Domain& d):old(d.node.size()),before(d.tri.size()){
        R low=inf;
        for(const auto& a:d.node)low=min(low,a.pos.z);
        upper=std::sqrt(6.L*g*max(0.L,d.par.head-low));
    }
    void start(const Domain& d,R dt,R input){
        const auto* b=d.book.x;
        jump=b[JumpLoss];mix=b[MixLoss];visc=b[ViscousLoss];drag=b[DragLoss];
        source=b[EntryWork]-input;
        for(int k:d.gate){
            const auto& e=d.edge[k];
            for(int j=0;j<2;j++){
                const auto& a=d.node[j?e.j:e.i];
                const R linear=e.in[j]*(a.level()-a.u.sq()/(2.L*g))
                              -e.extra[j]*a.u.dot(e.n)/g;
                source-=dt*linear;
            }
        }
        for(int i=0;i<int(old.size());i++){
            const auto& a=d.node[i];
            old[i]={a.level(),a.h,a.v,a.u};
        }
        for(int i=0;i<int(before.size());i++){
            const auto& t=d.tri[i];
            before[i].potential=t.potential;
            for(int j=0;j<3;j++)before[i].corner[j]=t.w[j]*d.node[t.v[j]].h;
        }
    }
    void finish(const Domain& d,int period,R dt,R defect,R wet){
        auto* q=records+std::size_t(d.total_steps-1)*WorkSize;
        const auto* b=d.book.x;
        q[At]=d.time;q[Period]=period;q[Step]=d.total_steps;q[Duration]=dt;
        q[Measured]=defect;q[BedDrag]=b[DragLoss]-drag;q[HeadJump]=b[JumpLoss]-jump;
        q[WaterMix]=b[MixLoss]-mix;q[Diffusion]=b[ViscousLoss]-visc;q[InputLost]=source;
        R top=-inf,normal=0.;
        for(int i=0;i<int(before.size());i++){
            const auto& t=d.tri[i];const auto& last=before[i];
            R linear=0.,water=0.;bool start=false;
            for(int j=0;j<3;j++){
                const int k=t.v[j];
                const auto& a=d.node[k];
                const R v=t.w[j]*a.h;
                start|=(a.h>0.L&&old[k].h==0.L);
                linear+=old[k].head*(v-last.corner[j]);
                water+=last.corner[j];
            }
            R change=t.potential-last.potential-linear;
            q[start?GeometryNew:GeometryRest]+=change;
            if(start){q[NewCells]++;q[PriorVolume]+=water;}
            if(change>top){top=change;q[TriangleIndex]=i;}
            normal+=linear;
        }
        q[LargestGeo]=top;
        R now_speed=0.,now_depth=0.;
        int pos=-1,mm=-1;
        for(int i=0;i<int(old.size());i++){
            const auto& a=d.node[i];
            normal-=old[i].head*(a.v-old[i].v);
            q[VelocityCost]+=a.v*(a.u-a.friction-old[i].u).sq()/(2.L*g);
            if(a.h==0.L)continue;
            now_speed=max(now_speed,a.u.norm());
            now_depth=max(now_depth,a.h);
            if(nearest[i]<0.)continue;
            if(pos<0||nearest[i]<nearest[pos])pos=i;
            if(a.h>.001L&&(mm<0||nearest[i]<nearest[mm]))mm=i;
        }
        q[InverseWork]=normal;
        q[Closure]=defect-q[GeometryNew]-q[GeometryRest]-normal-q[VelocityCost]+source+
                   q[BedDrag]+q[HeadJump]+q[WaterMix]+q[Diffusion];
        q[NewArea]=wet;
        reach+=dt*max(upper,max(now_speed,speed)+2.L*std::sqrt(g*max(now_depth,depth)));
        speed=now_speed;depth=now_depth;
        q[SpeedReach]=reach;q[Fastest]=speed;q[Deepest]=depth;
        q[PositiveNode]=pos;q[FirstMm]=mm;
        if(pos>=0)q[PositiveDepth]=d.node[pos].h;
        if(mm>=0)q[DepthMm]=d.node[mm].h;
    }
};
