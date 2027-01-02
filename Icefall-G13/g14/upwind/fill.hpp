#pragma once
#include <algorithm>
#include <vector>

// Prefix capacities form a chain. Pool adjacent increments with decreasing
// slopes, retaining the last physical ceiling in each pooled block.
extern "C" void quota(int n,const double *cap,const double *demand,double *out){
    std::vector<int> order;
    for(int i=0;i<n;i++){
        if(demand[i]>0)order.push_back(i);
        else out[i]=0.;
    }
    std::sort(order.begin(),order.end(),[&](int a,int b){return cap[a]<cap[b];});
    struct Part {int first,end;long double top,base,ask;};
    auto room=[](const Part& b){return b.top-b.base;};
    std::vector<Part> blocks;
    int i=0;
    while(i<int(order.size())){
        int begin=i;
        long double ask=0;
        double head=cap[order[i]];
        while(i<int(order.size())&&cap[order[i]]==head)ask+=demand[order[i++]];
        Part next={begin,i,head,blocks.empty()?0.L:blocks.back().top,ask};
        while(!blocks.empty()){
            Part left=blocks.back();
            if(room(left)*next.ask<=room(next)*left.ask)break;
            next.first=left.first;
            next.base=left.base;
            next.ask+=left.ask;
            blocks.pop_back();
        }
        blocks.push_back(next);
    }
    for(auto b:blocks){
        long double f=std::min(1.L,room(b)/b.ask);
        for(int k=b.first;k<b.end;k++){
            int j=order[k];out[j]=double(f*demand[j]);
        }
    }
}
