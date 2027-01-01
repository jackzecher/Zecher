    // A row with no incident face satisfies A*z=A*(bed+pot) at the
    // initial iterate. Its residual is identically zero, its search
    // direction stays zero and no sediment can move through it.
    // Keep the reported active set and original order of all neighbors.
    vector<I> isolated;
    {
        vector<I> to(n,-1);
        I used=0;
        for(I a=0;a<n;a++){
            I i=on[a];
            if(q[a]==q[a+1] && A[i]>0 && std::isfinite(inv[a]) &&
               std::isfinite(rhs[a]) && dg[a]==A[i] &&
               rhs[a]==dg[a]*(bed[i]+pot[i]))isolated.push_back(i);
            else to[a]=used++;
        }
        // A nonreciprocal test graph may have incoming terms despite a
        // zero outgoing degree. Leave the full operator in place then.
        for(I j:J)if(to[j]<0){isolated.clear();break;}
        if(!isolated.empty()){
            for(I& j:J)j=to[j];
            for(I a=0;a<n;a++)if(to[a]>=0){
                I u=to[a];
                q[u]=q[a]; on[u]=on[a]; dg[u]=dg[a];
                inv[u]=inv[a]; rhs[u]=rhs[a];
            }
            n=used;
            q[n]=J.size();
            dg.resize(n);
        }
    }
