// Serial traversal. The original downstream choice still scans st in BFS order.
for(I a=0;a<(I)S.size();a++){
    I i=S[a];
    const Patch& row=geometry(i);
    const auto& st=row.ids;
    D gx=0,gy=0,sl=0,sa=row.total;
    for(size_t h=1;h<st.size();h++){
        I j=st[h];
        D dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1];
        D s=wet[j]?1:-1;
        gx+=s*A[j]*dx;
        gy+=s*A[j]*dy;
        if(!wet[j]) sl+=row.weight[h];
    }
