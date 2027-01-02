// Local constitutive law for the implicit solve. Heights measured vertically.
// K0 already includes opening weathering and the common river multiplier.
struct Stack {
    int n;
    const double *base,*factor;
    double rotten;
    int position(int first,double h,double d) const {
        int j=first;
        while(j>=0 && d>h-base[j])--j;
        return j;
    }
    double scale(double material,double fraction,int j) const {
        double k=material*factor[j];
        return (1.-fraction)*k+fraction*std::max(k,rotten);
    }
    double local(int first,int j,double K0,double material,double fraction) const {
        if(j==first)return K0;
        return K0*(scale(material,fraction,j)/scale(material,fraction,first));
    }
    double intercept(int first,int end,double h,double K0,double material,double fraction) const {
        if(end>=first)return 0.;
        double K=local(first,end,K0,material,fraction);
        double correction=0.;
        for(int j=first;j>end;--j){
            double t=h-base[j];
            correction+=t*(1.-K/local(first,j,K0,material,fraction));
            h=base[j];
        }
        return correction;
    }
    // Independently integrate exhausted layers and the last partial portion.
    double cost(int first,int end,double h,double d,double K0,double material,double fraction) const {
        if(end==first)return d/K0;
        double sum=0.;
        for(int j=first;j>end;--j){
            double t=h-base[j];
            sum+=t/local(first,j,K0,material,fraction);
            h=base[j]; d-=t;
        }
        return sum+d/local(first,end,K0,material,fraction);
    }
};

extern "C" int work_curve(int n,const double* base,const double* factor,double rotten,int first,
    double h,double d,double K0,double material,double fraction,double* values){
    if(first<0||first>=n||d<0.||h<=base[first]||h>base[first+1])return -2;
    Stack s{n,base,factor,rotten};
    int k=s.position(first,h,d);
    if(k<0)return -1;
    values[0]=s.local(first,k,K0,material,fraction);
    values[1]=s.intercept(first,k,h,K0,material,fraction);
    values[2]=s.cost(first,k,h,d,K0,material,fraction);
    return k;
}
