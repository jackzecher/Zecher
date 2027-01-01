// Input values remain exactly those of the original binary64 mesh.
extern "C" int run(int n,int t,int e,const double* points,const int* triangles,
                   const int* faces,const double* crest,const double* state,
                   const double* config,int intervals,const double* times,
                   join::R* totals,join::R* vertices,join::R* elements,join::R* side){
    using namespace join;
    vector<Point> geometry(n);
    for(int i=0;i<n;i++)
        geometry[i]={{points[3*i],points[3*i+1]},points[3*i+2]};
    vector<R> c(crest,crest+e),s(state,state+3*n),p(config,config+7),clock(times,times+intervals);
    return precise(n,t,e,geometry.data(),triangles,faces,c.data(),s.data(),p.data(),
                   intervals,clock.data(),totals,vertices,elements,side);
}
