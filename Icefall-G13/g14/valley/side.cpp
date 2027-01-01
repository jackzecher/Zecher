// Audit native faces touching a transverse segment of the original observation.
// Side 0 is to the right of the path, side 1 to the left.
#include "rays.cpp"
extern "C" int along_side(const Map*M,int n,int use,const int*i,const double*f,const double*r,
                          const int*side,const int*mask,double*result)TRY{
    Walk w{};
    for(int j=0;j<n;j++){
        check(i[j]>=0&&i[j]<M->n&&f[j]>0.&&f[j]<1.&&r[j]>0.,"invalid bank");
        check(side[j]==0||side[j]==1,"bad bank direction");
        w.trace(*M,i[j],use);
        double left=w.length()*f[j];
        bool found=false;
        for(auto l:w.legs){
            P v=l.end-l.start;
            double len=norm(v);
            if(left>len){left-=len;continue;}
            check(len>0.,"zero chord");
            P p=l.start+(left/len)*v;
            P d={-v.y/len,v.x/len};
            if(!side[j])d=(-1.)*d;
            int touched=0,first=-1,count=0,t=l.t;
            double ineligible=0.,length=r[j];
            for(int k=0;k<M->m;k++){
                double dist=0.,frac=0.;
                int e=M->exit(t,p,d,dist,frac);
                bool stop=dist>=length-1.e-9;
                double step=stop?length:dist;
                if(step>1.e-9){
                    int tags=0;
                    for(int a=0;a<3;a++)tags|=mask[M->tri[3*t+a]];
                    check((tags==0)==bool(M->land[t]),"face classification mismatch");
                    touched|=tags;
                    if(first<0)first=tags;
                    if(tags)ineligible+=step;
                    count++;
                }
                p=p+step*d;
                if(stop){
                    for(double x:{M->height(t,p),double(l.facet),double(w.kind),double(touched),
                                  double(first),ineligible,double(count)})*result++=x;
                    found=true;
                    break;
                }
                int h=M->twin[e];
                check(h>=0,"past domain edge");
                t=h/3;length-=step;
            }
            break;
        }
        check(found,"unresolved bank");
    }
    return 0;
}CATCH
