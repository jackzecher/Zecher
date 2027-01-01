"""Inject an independently selectable failed-wedge contact experiment."""


def once(text,old,new):
    if text.count(old)!=1:
        raise RuntimeError(f"Unexpected source count for {old[:60]}")
    return text.replace(old,new,1)


def append_contact(cpp):
    """Add an entry, preserving the original to guarantee paired controls."""
    a=cpp.index('X int slides(')
    b=cpp.index('// ---- marine:',a)
    part=cpp[a:b]
    part=once(part,'X int slides(', 'X int slides_contact(')
    part=once(part,'D hdeep){','''D hdeep,
        const D*cover,D friction_ice,D*contact_book){
  contact::Wedge debris(N,p,nb,L,A,ice,up,cover,bed,sed,onice,contact_book,Sdep,friction_ice);
''')
    # Keep the pressure-buttressed failure geometry. A rupture entirely
    # beneath ice can shed grains on the bed without leaping to the surface.
    part=once(part,'bed[j]-=d;e[j]=z;slid[j]+=d;scar[j]=0;', '''slid[j]+=d;scar[j]=0;
       if(ice[j]>5.){sed[j]+=d;contact_book[1]+=d*A[j];}
       else{bed[j]-=d;e[j]=z;debris.add(j,d);}''')
    a=part.index('    // runout, ordered')
    b=part.index('  book[0]=ev;',a)
    part=part[:a]+'''    int status=debris.spread(e.data());
    if(status!=0)return status;
  }
'''+part[b:]
    return cpp+'\n#include "contact.hpp"\n'+part


def apply_contact(source):
    i=source.index('        lib.slides(')
    j=source.index('; f[\'onice\']',i)
    invoke=source[i:j].strip()
    new=invoke.replace('lib.slides(', 'lib.slides_contact(')
    new=new[:-1]+",v(f['onice']),d(s.par.get('ice_mu',.10)),v(contact_diag))"
    code='''        if s.par.get('contact',False):
            contact_diag=np.zeros(16)
            status='''+new+'''
            if status<0:
                raise ArithmeticError(('slide contact',status))
            if abs(sb[1]-sum(contact_diag[1:3]))>1.e-8+1.e-10*sb[1]:
                raise ArithmeticError(('release',sb[1],contact_diag))
            if abs(oni.sum()-contact_diag[4])>1.e-8+1.e-10*sb[1]:
                raise ArithmeticError(('cover',oni.sum(),contact_diag))
            s._cargo['contact']=dict(zip(('events','basal_m3','mobile_m3','dry_m3','ice_m3',
                'loss_m4','distance_m4','max_residual_m3','max_energy_error_m4','max_sweeps'),
                map(float,contact_diag)))
        else:
            '''+invoke+'''
        '''
    revised=source[:i]+code+source[j+2:]
    compile(revised,'form.py','exec')
    return revised
