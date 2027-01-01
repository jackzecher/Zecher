// Zero-trial residual of the same two by two momentum equations. Form
// the common signed mass law before dividing by either trial velocity.
// Scaling is symmetric under interchanging the two sides.
if(x==0.&&a.m){
    Real scale=max(max(d.m,a.m),Real(t.eta));
    Real l=d.m/scale,r=a.m/scale,e=t.eta/scale;
    Real det=min(d.m,a.m)*max(l,r)+t.eta*(l+r);
    Real normal=.5L*((r+2.*e)*left+(l+2.*e)*right);
    Real water=Real(dt)*((normal>0.?t.d.A:t.a.A)*normal
                         +.5*c*(t.d.A-t.a.A)*det);
    Real stabilizer=.5*dt*c*t.d.A*(d.m/d[V]);
    if(water!=0.){
        t.r=-water/((det/denom)*(denom+stabilizer));
    }else{
        t.ud=double(((r+e)*left+e*right)/det);
        t.ur=double(((l+e)*right+e*left)/det);
    }
    return t;
}
