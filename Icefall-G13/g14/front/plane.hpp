// Geometry on the reference triangle. Affine source hats plus compact
// interior corrections. R is the long-double state type of the tested build.
#pragma once
#include "state.hpp"
namespace join {
inline R cross(Vec a,Vec b){return a.x*b.y-a.y*b.x;}
inline R moment(R area,R h,R b,R c,R x,R y,R z){
    R t=h+b+c;
    return area*(t*(x+y+z)+h*x+b*y+c*z+.5L*(t*t+h*h+b*b+c*c))/12.L;
}
struct Reach {
    R f[3][3]{};
    R& at(int i,int j){return f[i][j];}
    R joint(int i,int j)const{return max(0.L,f[i][j]+f[j][i]-1.L);}
    R weight(int i)const{
        int j=(i+1)%3,k=(i+2)%3;
        R u=f[i][j],v=f[i][k];
        return u*v+.5L*(joint(i,j)*f[j][k]*(1.L-v)+joint(i,k)*f[k][j]*(1.L-u));
    }
};
struct Polygon {
    int n{};
    Vec p[14];
    void retain(R a,R b,R c){
        // Keep a*x + b*y + c >= 0 on the reference triangle.
        if(!n)return;
        Vec q[14];
        int count=0;
        Vec v=p[n-1];
        R before=a*v.x+b*v.y+c;
        for(int i=0;i<n;i++){
            const auto x=p[i];
            R now=a*x.x+b*x.y+c;
            if((before<0.L&&now>0.L)||(before>0.L&&now<0.L)){
                q[count++]=v+(x-v)*(before/(before-now));
            }
            if(now>=0.L)q[count++]=x;
            v=x;before=now;
        }
        n=count;
        for(int i=0;i<n;i++)p[i]=q[i];
    }
    R fraction()const{
        R v=0.;
        for(int i=1;i+1<n;i++)v+=cross(p[i]-p[0],p[i+1]-p[0]);
        return v;
    }
};
struct Hat {
    Vec p,q,r;
    R h,det;
    int group;
    R value(Vec x)const{return h*cross(q-x,r-x)/det;}
};
inline R intersect(const Hat& a,const Hat& b){
    // Exact integral of the product of two linear hats on their overlap,
    // expressed per area of the parent.
    Polygon p{3,{a.p,a.q,a.r}};
    for(auto side:{std::pair{b.p,b.q},std::pair{b.q,b.r},std::pair{b.r,b.p}}){
        Vec u=side.second-side.first;
        p.retain(-u.y,u.x,-cross(u,side.first));
        if(p.n<3)return 0.;
    }
    R x=a.value(p.p[0]),y=b.value(p.p[0]),v=a.value(p.p[1]),w=b.value(p.p[1]);
    R out=0.;
    for(int j=2;j<p.n;j++){
        R h=a.value(p.p[j]),k=b.value(p.p[j]);
        R area=cross(p.p[j-1]-p.p[0],p.p[j]-p.p[0]);
        out+=area*((x+v+h)*(y+w+k)+x*y+v*w+h*k)/12.L;
        v=h;w=k;
    }
    return out;
}
struct Shape {
    R covered{},potential{};
};
struct Roof {
    const R* z;
    int n=0;
    Hat items[15];
    R energy=0.;
    R bed(Vec p)const{return z[0]+(z[1]-z[0])*p.x+(z[2]-z[0])*p.y;}
    void append(Vec p,Vec q,Vec r,R h,int label){
        R det=cross(q-p,r-p);
        if(h==0.L||det==0.L)return;
        need(det>0.L,"inverted basis");
        Hat a{p,q,r,h,det,label};
        energy+=det*h*(2.L*bed(p)+bed(q)+bed(r)+h)/12.L;
        for(int j=0;j<n;j++)if(items[j].group!=label)energy+=intersect(items[j],a);
        items[n++]=a;
    }
};
inline Shape surface(const Reach& d,const R* h,const R* z){
    const auto& f=d.f;
    if(f[0][1]==1.L&&f[0][2]==1.L&&f[1][0]==1.L&&f[1][2]==1.L&&f[2][0]==1.L&&f[2][1]==1.L)
        return {1.L,moment(1.L,h[0],h[1],h[2],z[0],z[1],z[2])};
    // If no opposing intervals overlap, the three triangular interiors
    // are disjoint. Compute their areas as products, avoiding the difference
    // of two nearly equal areas at the first advancing step.
    int connected=0,last=0;
    for(int i=0;i<3;i++)if(d.joint(i,(i+1)%3)>0.L){connected++;last=i;}
    auto wedge=[&](int i){
        int j=(i+1)%3,k=(i+2)%3;
        R a=f[i][j],b=f[i][k];
        R left=z[i]+a*(z[j]-z[i]),right=z[i]+b*(z[k]-z[i]);
        return Shape{a*b,a*b*h[i]*(2.L*z[i]+left+right+h[i])/12.L};
    };
    if(!connected){
        Shape out;
        for(int i=0;i<3;i++){
            auto v=wedge(i);
            out.covered+=v.covered;out.potential+=v.potential;
        }
        return out;
    }
    R area=0.;
    if(connected==1){
        int i=last,j=(i+1)%3,k=(i+2)%3;
        R u=f[i][k],v=f[j][k],frac=u+v*(1.L-u);
        const auto tail=wedge(k);
        area=frac+tail.covered;
        if(f[i][j]==1.L&&f[j][i]==1.L&&u<1.L&&v<1.L&&frac>0.L){
            // The correction equals the average of both diagonals at full
            // mutual contact. Remove their exact potential variance.
            R a=h[i],b=h[j],l=z[i],m=z[j],x=l+u*(z[k]-l),y=m+v*(z[k]-m);
            R first=moment(u,a,b,0.,l,m,x)+moment(v*(1.L-u),b,0.,0.,m,x,y);
            R second=moment(v,a,b,0.,l,m,y)+moment(u*(1.L-v),a,0.,0.,l,x,y);
            R diff=(a*v*(1.L-u)-b*u*(1.L-v))/frac;
            return {area,tail.potential+.5L*(first+second)-frac*diff*diff/48.L};
        }
    }else{
        Polygon dry{3,{{0.,0.},{1.,0.},{0.,1.}}};
        for(int i=0;i<3;i++){
            int j=(i+1)%3,k=(i+2)%3;
            if(d.joint(i,j)<=0.L)continue;
            R a=1.L-f[i][k],b=1.L-f[j][k];
            R coeff[3]={0.,0.,0.};
            coeff[i]=-b;coeff[j]=-a;
            if(!a||!b){dry.n=0;break;}
            dry.retain(coeff[1]-coeff[0],coeff[2]-coeff[0],a*b+coeff[0]);
        }
        area=1.L-dry.fraction();
    }
    Roof roof{z,0,{},0.};
    constexpr Vec base[3]={{0.,0.},{1.,0.},{0.,1.}};
    for(int i=0;i<3;i++){
        int j=(i+1)%3,k=(i+2)%3;
        Vec a=base[i],b=base[j],c=base[k];
        roof.append(a,a+(b-a)*f[i][j],a+(c-a)*f[i][k],h[i],i);
        R join=d.joint(i,j);
        if(join<=0.L)continue;
        R u=f[i][k],v=f[j][k],frac=u+v*(1.L-u);
        if(frac<=0.L||u*v==1.L)continue;
        R wi=v*(1.L-u)/frac,wj=u*(1.L-v)/frac;
        R peak=.5L*join*(wi*h[i]+wj*h[j]);
        Vec x=a+(c-a)*u,y=b+(c-b)*v;
        Vec apex=a*wi+b*wj+c*(u*v/frac);
        // A diagonal intersection on the boundary would change the shared
        // trace. Use an interior point with identical integrated mass there.
        if(u==1.L||v==1.L||u==0.L||v==0.L)apex=(a+b+x+y)*.25L;
        roof.append(apex,a,b,peak,3+i);
        roof.append(apex,b,y,peak,3+i);
        roof.append(apex,y,x,peak,3+i);
        roof.append(apex,x,a,peak,3+i);
    }
    return {area,roof.energy};
}
extern "C" int geometry(int n,const double* values,R* output){
    try{
        for(int l=0;l<n;l++){
            const auto* v=values+12*l;
            R h[3]={v[0],v[1],v[2]},z[3]={v[3],v[4],v[5]};
            Reach d;
            for(int i=0;i<3;i++){
                d.f[i][(i+1)%3]=v[6+2*i];
                d.f[i][(i+2)%3]=v[7+2*i];
            }
            auto s=surface(d,h,z);
            output[5*l]=s.covered;output[5*l+1]=s.potential;
            for(int i=0;i<3;i++)output[5*l+2+i]=d.weight(i)*h[i]/3.L;
        }
        return 0;
    }catch(...){return 1;}
}
}
