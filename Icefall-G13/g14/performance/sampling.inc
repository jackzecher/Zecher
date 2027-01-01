// These loops replace NumPy operations, which round at each multiplication.
// In particular the complement of the TWO stored barycentric weights is f32.
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC push_options
#pragma GCC optimize ("no-fast-math","fp-contract=off")
#elif defined(__clang__)
#pragma clang fp contract(off)
#endif
X void g14_grid(I n, I nt, const I*tri, const I*index, const float*a,
                const float*b, const D*value, D*out) {
    for(I i=0; i<n; ++i) {
        const I t = index[i] < 0 ? nt+index[i] : index[i];
        const I *f=tri+3*t;
        const float c=1.f-a[i]-b[i];
        out[i]=(value[f[0]]*a[i]+value[f[1]]*b[i])+value[f[2]]*c;
    }
}

// Keep the original adjacency order. These operations never require expanding
// the CSR rows to six node-length arrays of indices and edge differences.
X void g14_maxgrade(I n,const I*p,const I*nb,const D*L,const D*bed,D*out) {
    for(I i=0; i<n; ++i) {
        D top=0.;
        for(I j=p[i]; j<p[i+1]; ++j) {
            const D grade=std::abs(bed[i]-bed[nb[j]])/L[j];
            if(grade>top || std::isnan(grade)) top=grade;
        }
        out[i]=top;
    }
}
X void g14_adjacent(I n,const I*p,const I*nb,const uint8_t*ocean,uint8_t*out) {
    for(I i=0;i<n;++i) {
        out[i]=0;
        for(I j=p[i];j<p[i+1];++j) if(ocean[nb[j]]==1){out[i]=1; break;}
    }
}
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC pop_options
#endif
