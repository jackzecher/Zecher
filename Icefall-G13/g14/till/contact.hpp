// Conservative, dissipative Coulomb end member for instantaneous release
// of a failed wedge. Deliberately no inherited point source at its toe.
// Body locations supply their own gravitational head. The resting bed and
// pre-existing ice-borne cover are supports, never additional mobile mass.
namespace contact {
struct Wedge {
    const int *p,*nb;
    const double *L,*A,*H,*up,*cover;
    double *bed,*sed,*on,*book;
    double land_mu,ice_mu;
    std::vector<double> mobile;
    std::vector<int> exposed,next,seen;
    std::vector<unsigned char> tagged,queued;
    Wedge(int n,const int *p_,const int *nb_,const double *L_,const double *a_,
          const double *h_,const double *u_,const double *c_,double *b_,double *s_,
          double *o_,double *q_,double md,double mi):
        p(p_),nb(nb_),L(L_),A(a_),H(h_),up(u_),cover(c_),bed(b_),sed(s_),on(o_),
        book(q_),land_mu(md),ice_mu(mi),mobile(n,0.),tagged(n,0),queued(n,0){}
    double height(int i)const{
        return bed[i]+(H[i]>5.?H[i]+cover[i]+on[i]/A[i]:0.);
    }
    double mu(int i)const{
        if(H[i]>5.)return ice_mu;
        double ratio=up[i]/2.5e4;
        return .18+(land_mu-.18)/(1.+ratio*ratio);
    }
    void add(int i,double thickness){
        mobile[i]+=thickness;
        if(!tagged[i]){tagged[i]=1;seen.push_back(i);}
    }
    int spread(double *e){
        double v0=0.,z0=0.,v1=0.,z1=0.,loss=0.,extent=0.;
        exposed=seen;
        for(int i:seen){
            double v=mobile[i]*A[i];
            v0+=v;
            z0+=v*(height(i)+.5*mobile[i]);
        }
        int sweep=0;
        while(!exposed.empty()){
            if(++sweep>8192)return -30;
            std::sort(exposed.begin(),exposed.end(),[&](int i,int j){
                double a=height(i)+mobile[i],b=height(j)+mobile[j];
                return a>b||(a==b&&i<j);
            });
            next.clear();
            auto tag=[&](int k){
                if(mobile[k]>0.&&!queued[k]){queued[k]=1;next.push_back(k);}
            };
            for(int i:exposed){
                if(mobile[i]<=0.)continue;
                double z=height(i)+mobile[i],slope=0.,over=0.,drop=0.,length=0.;
                int j=-1;
                for(int k=p[i];k<p[i+1];k++){
                    int r=nb[k];
                    double rise=z-height(r)-mobile[r];
                    double extra=rise-.5*(mu(i)+mu(r))*L[k];
                    if(extra>.001&&extra/L[k]>slope){
                        j=r;slope=extra/L[k];over=extra;drop=rise;length=L[k];
                    }
                }
                if(j<0)continue;
                double available=mobile[i]*A[i],inv=1./A[i]+1./A[j];
                double transfer=std::min(available,over/inv);
                if(!(transfer>0.))return -31;
                mobile[i]=transfer>=available?0.:mobile[i]-transfer/A[i];
                add(j,transfer/A[j]);
                loss+=transfer*(drop-.5*transfer*inv);
                extent+=transfer*length;
                tag(i);tag(j);
                for(int k=p[i];k<p[i+1];k++)tag(nb[k]);
            }
            for(int i:next)queued[i]=0;
            exposed.swap(next);
        }
        for(int i:seen){
            double h=mobile[i],v=h*A[i];
            z1+=v*(height(i)+.5*h);
            v1+=v;
            if(H[i]>5.){on[i]+=v;book[4]+=v;}
            else{bed[i]+=h;e[i]+=h;sed[i]+=h;book[3]+=v;}
            tagged[i]=0;mobile[i]=0.;
        }
        seen.clear();
        book[0]++;
        book[2]+=v0;
        book[5]+=loss;
        book[6]+=extent;
        book[7]=std::max(book[7],std::abs(v1-v0));
        book[8]=std::max(book[8],std::abs(z0-z1-loss));
        book[9]=std::max(book[9],double(sweep));
        if(!std::isfinite(z0+z1+loss+v0+v1)||loss<0.)return -32;
        if(std::abs(v1-v0)>1.e-8+1.e-10*v0)return -33;
        if(std::abs(z0-z1-loss)>1.e-5+1.e-10*(std::abs(z0)+std::abs(z1)+loss))return -34;
        return 0;
    }
};
}
