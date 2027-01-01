// Inside drift(), scoped to one call. Keep the original center-first BFS order.
// Only the mesh and kernel weights are immutable. Never cache wet, pos or flux.
struct Patch {
    vector<I> ids;
    vector<D> weight;
    D total=0;
};
vector<Patch> patches;
vector<I> slot(N,-1), tag(N,-1);
auto geometry=[&](I i) -> const Patch& {
    if(slot[i]>=0) return patches[slot[i]];
    slot[i]=patches.size();
    patches.emplace_back();
    Patch& row=patches.back();
    row.ids.reserve(128);
    row.weight.reserve(128);
    row.ids.push_back(i);
    row.weight.push_back(0.);
    tag[i]=i;
    for(size_t h=0;h<row.ids.size() && row.ids.size()<220;h++){
        I u=row.ids[h];
        for(I k=p[u];k<p[u+1];k++){
            I j=nb[k];
            if(tag[j]==i) continue;
            D dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1];
            if(dx*dx+dy*dy>R*R) continue;
            tag[j]=i;
            row.ids.push_back(j);
            D ws=A[j]*exp(-(dx*dx+dy*dy)/(8*pitch*pitch));
            row.weight.push_back(ws);
            row.total+=ws;
        }
    }
    return row;
};
