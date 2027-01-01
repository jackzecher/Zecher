#pragma once
#include <algorithm>
#include <numeric>
#include <vector>
// All withdrawals with a ceiling <= c share c units of room. A group of
// demands at exactly the same head gets the same scale, regardless of ID.
// This is a conservative simultaneous allocation, NOT a maximal packing.
extern "C" void quota(int n, const double* cap, const double* request, double* accepted){
    std::vector<int> order(n);
    std::iota(order.begin(),order.end(),0);
    std::sort(order.begin(),order.end(),[&](int i,int j){return cap[i]<cap[j];});
    std::vector<long double> sums(n);
    long double total=0;
    for(int k=0;k<n;k++) sums[k]=(total+=request[order[k]]);
    long double scale=1;
    for(int k=n-1;k>=0;k--){
        int i=order[k];
        if((k+1==n||cap[i]<cap[order[k+1]]) && sums[k]>0)
            scale=std::min(scale,cap[i]/sums[k]);
        accepted[i]=static_cast<double>(request[i]*scale);
    }
}
