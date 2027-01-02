     // Observe *accepted* mass fluxes of the native finite volume solve,
     // after the adaptive rejection test and before changing dt. time-weight
     // them into nonoverlapping reporting windows. No input is modified.
     if(n_frame>0){
        const D win=years/D(n_frame), begin=years-left,end=begin+dt;
        I first=std::max(0,(I)std::floor(begin/win));
        for(I slot=first;slot<n_frame&&slot*win<end;slot++){
            const D w=(std::min(end,(slot+1)*win)-std::max(begin,slot*win))/win;
            if(w<=0.)continue;
            D *out=frame+(long long)slot*7*NN;
            for(I a=0;a<m;a++){
                I k=cell[a];
                D he=.5*(x[a]+old[a]);
                if(he<=0.)continue;
                // px, qx and py, qy are the coefficients in the final
                // implicit balance. Their signed differences use solved H.
                D east=E_[a]<0?0.:px[k]*x[a]-qx[k]*x[E_[a]];
                D west=W_[a]<0?0.:px[k-1]*x[W_[a]]-qx[k-1]*x[a];
                D north=N_[a]<0?0.:py[k]*x[a]-qy[k]*x[N_[a]];
                D south=S_[a]<0?0.:py[k-n]*x[S_[a]]-qy[k-n]*x[a];
                D sliding=Gs/(Gs+Gd*he*he);
                out[k]+=w*he;
                out[k+NN]+=w*(east+west)*.5/dx;
                out[k+2*NN]+=w*(north+south)*.5/dx;
                out[k+3*NN]+=w*he*(sliding+1.25*(1.-sliding));
                out[k+4*NN]+=w*sk[a]*x[a]/dt;
                out[k+5*NN]+=w*cv_[a]*x[a]/dt;
                out[k+6*NN]+=w*(he>5.);
            }
        }
     }
