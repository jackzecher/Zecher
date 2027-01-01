// Simultaneous connectivity to prescribed sources, up to measure-zero endpoints.
// Each vertex opens on a single interval of normalized time. A path is live
// exactly on the intersection of those intervals, with no waiting or storage.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <queue>
#include <vector>

namespace {
struct Span { double lo, hi; };
struct Message {
    double lo, hi;
    int point;
    bool operator<(const Message& q) const {
        if (hi != q.hi) return hi < q.hi;
        if (lo != q.lo) return lo > q.lo;
        return point > q.point;
    }
};
Span active(double u, double v) {
    if (u <= 0 && v <= 0) return {1,0};
    if (u >= 0 && v >= 0) return {0,1};
    double f = u/(u-v);
    return u < 0 ? Span{f,1} : Span{0,f};
}
}

// Each new message is contained in its parent. Processing in descending
// upper time means all previous intervals at a vertex end no earlier than
// this candidate. Only time strictly below their smallest lower endpoint
// can be new. An earlier interval can begin after a gap. Never fill the gap.
extern "C" long long connect_time(
    int h, int w, int diagonal, const uint8_t* sources, const double* x, const double* y,
    double* duration, double* first, int* intervals, int ntest, const double* test,
    uint8_t* observed
) try {
    if (h <= 0 || w <= 0 || 1LL*h*w > 10000000 || ntest < 0) return -1;
    int n = w*h;
    std::priority_queue<Message> todo;
    std::vector<Span> open(n);
    std::vector<double> earliest(n,2.);
    for (int i=0; i<n; ++i) {
        if (!std::isfinite(x[i]) || !std::isfinite(y[i])) return -1;
        open[i] = active(x[i],y[i]);
        if (sources[i] && open[i].lo < open[i].hi)
            todo.push({open[i].lo,open[i].hi,i});
        duration[i]=first[i]=0.;
        intervals[i]=0;
    }
    std::fill(observed,observed+1LL*n*ntest,0);
    double top=1.;
    long long updates=0;
    while (!todo.empty()) {
        const auto m = todo.top();
        todo.pop();
        if (m.hi > top) return -2;
        top = m.hi;
        const int i = m.point;
        if (m.lo >= earliest[i]) continue;
        const double hi = std::min(m.hi,earliest[i]);
        if (hi <= m.lo) return -2;
        if (m.hi < earliest[i]) ++intervals[i];
        earliest[i] = m.lo;
        ++updates;
        duration[i] += hi-m.lo;
        first[i] += .5*(m.lo+hi)*(hi-m.lo);
        for (int k=0;k<ntest;++k)
            if (test[k]>m.lo && test[k]<=hi) observed[1LL*k*n+i]=1;
        const int row=i/w, col=i%w;
        for (int r=std::max(0,row-1); r<=std::min(h-1,row+1); ++r)
            for (int c=std::max(0,col-1); c<=std::min(w-1,col+1); ++c) {
                if (!diagonal && r!=row && c!=col) continue;
                const int j=r*w+c;
                const double a=std::max(m.lo,open[j].lo);
                const double b=std::min(hi,open[j].hi);
                if (a<b && a<earliest[j]) todo.push({a,b,j});
            }
    }
    return updates;
} catch (...) {
    return -3;
}
