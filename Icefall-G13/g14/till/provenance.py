"""Two passive labels on the exact same fluxes. No separate generation run."""
import ctypes as ct
import numpy as np
from stage_till import once

LABELS=('all_inherited','largest_source')
FIELDS=('stored','arrive','send','calved')


def label_code(transit,gravity):
    transit=once(transit,'double*trace){','double*trace,double*tags){')
    transit=once(transit,'using namespace boxes;', '''using namespace boxes;
    std::vector<D> upstream(2*n,0.);
    auto label=[&](I i,I k)->D*{return tags+8*i+4*k;};
    D releasedTag[2];''')
    transit=once(transit,'D to_sea=mobile*r.cover.calve+released*r.internal.calve;',
        '''D to_sea=mobile*r.cover.calve+released*r.internal.calve;
            for(I k=0;k<2;k++){
                D* x=label(i,k);
                D incoming=upstream[2*i+k];
                D parcel=x[0]*r.cover.pulse+incoming*r.cover.stream;
                x[0]=x[0]*(1.-r.cover.pulse)+incoming*(1.-r.cover.stream);
                upstream[2*i+k]=0.;
                releasedTag[k]=mobile>0.?parcel/mobile:0.;
                x[3]+=parcel*r.cover.calve;
            }''')
    transit=once(transit,'arrived[link.node]+=dc+ds;', '''if(ds>0.)for(I k=0;k<2;k++){
                    D v=ds*releasedTag[k];
                    label(i,k)[2]+=v;
                    label(link.node,k)[1]+=v;
                    if(link.receiver<0)label(link.node,k)[0]+=v;
                    else upstream[2*link.node+k]+=v;
                }
                arrived[link.node]+=dc+ds;''')
    transit=once(transit,'r.surface+=std::max(0.,cover_out-sent);',
        '''for(I k=0;k<2;k++)label(i,k)[0]+=std::max(0.,cover_out-sent)*releasedTag[k];
                r.surface+=std::max(0.,cover_out-sent);''')
    gravity=once(gravity,'double*trace){','double*trace,double*tags){')
    gravity=once(gravity,'stock[i]=volume>=avail?0.:stock[i]-volume/area[i];',
        '''for(int k=0;k<2;k++){
          double *from=tags+8*i+4*k,*to=tags+8*j+4*k;
          double sent=from[0]*(volume/avail);
          from[0]-=sent;
          from[2]+=sent;
          to[0]+=sent;
          to[1]+=sent;
      }
      stock[i]=volume>=avail?0.:stock[i]-volume/area[i];''')
    return transit,gravity


def check(a,b,label):
    err=np.abs(a-b)
    scale=np.maximum(np.abs(a),np.abs(b))
    if not np.all(err<=1.e-8+1.e-10*scale):
        raise ArithmeticError((label,err.max(),a.max(),b.max()))
    return float(err.max())


class Tags:
    def __init__(self,initial,area):
        a=initial*area
        j=int(np.argmax(a))
        self.area=area
        self.values=np.zeros((len(a),len(LABELS),len(FIELDS)))
        self.values[:,0,0]=a
        self.values[j,1,0]=a[j]
        self.source_node=j
        self.sites=int(np.count_nonzero(a))
        self.top=[dict(node=int(i),area_m2=float(area[i]),surface_m=float(initial[i]),volume_m3=float(a[i]))
                  for i in np.argsort(-a)[:10] if a[i]>0.]
        self.initial=self.values[:,:,0].copy()
        self.history=[]
        self.retired=np.zeros_like(self.initial)
        self.ledger=[]
        self.received=np.zeros_like(self.initial)
        self.dispatched=np.zeros_like(self.initial)
        self.peak_local=0.

    def start(self):
        self.previous=self.values[:,:,0].copy()
        self.values[:,:,1:]=0.
        return self.values.ctypes.data_as(ct.c_void_p)

    def stop(self,kind,record):
        tag=self.values
        present=tag[:,:,0]
        initial=self.previous
        arrived=tag[:,:,1]
        departed=tag[:,:,2]
        calved=tag[:,:,3]
        if not np.isfinite(tag).all() or tag.min()<0.:
            raise ArithmeticError(('invalid tag',np.min(tag)))
        residual=check(initial+arrived,present+departed+calved,'label local')
        check(arrived.sum(axis=0),departed.sum(axis=0),'label edge')
        current=record[:,5]+record[:,6] if kind=='transport' else record[:,3]
        check(np.maximum(present[:,0],current),current,'label surface')
        check(np.maximum(present[:,1],present[:,0]),present[:,0],'label subset')
        self.retired+=calved
        self.received+=arrived
        self.dispatched+=departed
        if kind=='gravity':
            off=record[:,4]<=0.
            self.retired[off]+=present[off]
            present[off]=0.
        check(self.initial.sum(axis=0),(present+self.retired).sum(axis=0),'remaining labels')
        check(self.initial+self.received,present+self.retired+self.dispatched,'accumulated label')
        self.history.append(dict(kind=kind,before_m3=initial.sum(axis=0).tolist(),
                stored_m3=present.sum(axis=0).tolist(),retired_m3=self.retired.sum(axis=0).tolist(),
                inbound_m3=arrived.sum(axis=0).tolist(),outbound_m3=departed.sum(axis=0).tolist(),
                calved_m3=calved.sum(axis=0).tolist(),max_node_error_m3=residual))
        self.peak_local=max(self.peak_local,residual)

    def report(self,selected,surface):
        rows=[]
        for node in selected:
            i=int(node)
            total=surface[i]*self.area[i]
            rows.append(dict(node=i,total_surface_m3=float(total),labels=[dict(
                kind=name,initial_m3=self.initial[i,k],received_m3=self.received[i,k],
                sent_m3=self.dispatched[i,k],retired_m3=self.retired[i,k],
                retained_m3=self.values[i,k,0]) for k,name in enumerate(LABELS)]))
        return dict(labels=LABELS,top=self.top,source_node=self.source_node,
           incoming_sites=self.sites,initial_m3=self.initial.sum(axis=0).tolist(),
           residual_max_m3=self.peak_local,operations=self.history,selected=rows)
