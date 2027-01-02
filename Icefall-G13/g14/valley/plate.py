"""Draw a measured plan view of the unedited planes and the pulse ledger."""
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape
import argparse
import json
import numpy as np
from terrain import DEFAULT, SEEDS
from windows import read
from continuation import reference

INK = '#172e39'
MUTED = '#495e67'
EDGE = '#c94b2f'
RAY = '#0d6861'
FLOW = '#1464bd'
FINE = '#d4712a'
STORE = '#88bfd2'


class Plate:
    def __init__(self, title, desc):
        self.parts = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="832" viewBox="0 0 1280 832">',
            f'<title>{escape(title)}</title><desc>{escape(desc)}</desc>',
            '<rect width="1280" height="832" fill="#fcfbf7"/>',
            '<g font-family="DejaVu Sans,sans-serif">']
        self.add = self.parts.append

    def text(self,x,y,label,size=15,color=INK,bold=False,anchor='start'):
        weight = 'bold' if bold else 'normal'
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                 f'font-weight="{weight}" text-anchor="{anchor}">{escape(label)}</text>')

    def rect(self,x,y,w,h,color):
        self.add(f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="{h}" fill="{color}"/>')

    def circle(self,p,r,color,attributes=''):
        self.add(f'<circle cx="{p[0]:.2f}" cy="{p[1]:.2f}" r="{r:.3f}" fill="{color}" {attributes}/>')

    def path(self,commands,color='none',stroke='none',width=.6,attrs=''):
        self.add(f'<path d="{commands}" fill="{color}" stroke="{stroke}" stroke-width="{width}" {attrs}/>')

    def save(self,path):
        path.write_text('\n'.join(self.parts+['</g></svg>'])+'\n')
        if path.stat().st_size > 150000:
            raise ValueError('split the plot')


def poly(x, closed=True):
    return 'M'+' '.join(f'{u:.2f},{v:.2f}' for u,v in x)+('Z' if closed else '')


def water_section(x,h):
    """Exactly intersect planar depth with triangle edges for plotting."""
    p = []
    for i in range(3):
        a,b = x[i-1],x[i]
        if (a[2]<h)!=(b[2]<h):
            p.append(a[:2]+(h-a[2])/(b[2]-a[2])*(b[:2]-a[:2]))
        if b[2]<h:
            p.append(b[:2])
    return np.asarray(p)


def contours(x,dz):
    for t in x:
        for h in np.arange(np.ceil(t[:,2].min()/dz)*dz,t[:,2].max(),dz):
            p = []
            for i in range(3):
                a,b = t[i-1],t[i]
                if (a[2]<h)!=(b[2]<h):
                    p.append(a[:2]+(h-a[2])/(b[2]-a[2])*(b[:2]-a[:2]))
            if len(p)==2:
                yield np.asarray(p)


def shade(heights):
    a,b,c = heights.transpose(1,0,2)
    normals = np.cross(b-a,c-a)
    z = (normals @ np.array([-.48,.4,.78]))/np.linalg.norm(normals,axis=1)
    low,high = np.array([101.,111.,111.]), np.array([250.,244.,227.])
    return np.rint(low+(high-low)*((z+1.)/2.)[:,None]).astype(int)


def draw(work,seed,label):
    r = reference(work,seed,label,60)
    m = r.mesh
    a = read(work,seed,label,60,0)
    meta = json.loads((work/'pulses'/str(seed)/label/'60-2-0.5-ref.json').read_text())
    site = meta['site']
    result = r.result
    title = {'peakCross':'The steepest outward bank slope',
             'peakProduct':'Where discharge times outward slope is greatest'}[label]
    desc = (f"Development seed {seed}. A prescribed {site['q']:.4f} cubic metres per second for 120 seconds. "
            "Left panel compares point routes. Right panel gives the stored water footprint at shutoff "
            "and deposition of 20 micrometre grains through 360 seconds on the same triangles.")
    svg = Plate(title,desc)
    svg.text(34,38,f'NATIVE TRIANGLES    /    {seed}    /    DONOR {site["donor"]}',14,RAY,True)
    svg.text(34,79,title,29,INK,True)
    svg.text(34,109, f'Viewer coordinates  {site["xyz"][0]:,.1f} m E, {site["xyz"][1]:,.1f} m N'
             f'     ·     Input  {site["q"]:.4f} m³/s for 120 s'
             f'     ·     Outward grade  {site["cross_grade"]:.3f} m/m',16,MUTED)
    svg.rect(34,127,1212,1,'#bdc7c4')
    svg.text(34,161,'A    Two forecasts',19,INK,True)
    svg.text(460,161,'B    Water and fine sediment',19,INK,True)
    svg.text(898,161,'C    Pulse budget at 360 s',19,INK,True)
    X = a.x[a.tri]
    X[:,:,2] += a.origin[2]
    span = np.ptp(X[:,:,2])
    dz = next(v for v in [1,2,5,10,20,50,100] if span/v < 28.)
    scale = 190./max(72.,np.max(abs(X[:,:,:2])))
    for panel,center in enumerate((232.,658.)):
        xy = lambda p: p*np.array([scale,-scale])+np.array([center,378.])
        shape = defaultdict(str)
        for t,c in zip(X,shade(X)):
            if panel:
                c = np.rint(.64*c+.36*np.array([251.,249.,244.])).astype(int)
            shape['#%02x%02x%02x'%tuple(c)] += poly(xy(t[:,:2]))
        for color,cmd in shape.items():
            svg.path(cmd,color,color,.6)
        svg.path(''.join(poly(xy(p),False) for p in contours(X,dz)),
                 stroke=INK,width=.62,attrs='opacity=".22"')
        if panel == 0:
            svg.path(''.join(poly(xy(t[:,:2])) for t in X),stroke=INK,width=.54,attrs='opacity=".19"')
            for p,color,width,dash in [(a.old,'white',6,''),(a.ray,'white',6,''),
                                       (a.ray,RAY,3.2,''),(a.old,EDGE,3.3,'stroke-dasharray="8 5"')]:
                svg.path(poly(xy(p),False),stroke=color,width=width,attrs=dash+' stroke-linejoin="round"')
            for route,color in [(a.old,EDGE),(a.ray,RAY)]:
                svg.circle(xy(route[-1]),5.5,color,'stroke="white" stroke-width="1.6"')
        else:
            cmd = []
            for t,h in zip(m.x[m.tri],r.wet[:,5]):
                wet = water_section(t,h)
                if len(wet):
                    cmd.append(poly(xy(wet)))
            svg.path(''.join(cmd),FLOW)
            # Circles denote the entire solid ledger in one control volume.
            # Their areas are proportional to the deposited volume.
            points = xy(m.x[m.tri,:2].mean(1))
            size = np.sqrt(r.dry[:,3]/result['inputs'][1])*32.
            svg.add('<g opacity=".75">')
            for p,radius in zip(points,size):
                if radius>=.0005:
                    svg.circle(p,radius,FINE)
            svg.add('</g>')
            out = m.conn[:,1]<0
            q = (r.wet_flux+r.dry_flux)[out]
            for row in q[q[:,0]>0.]:
                point = xy(row[6:8]/row[0])
                radius = np.sqrt(row[0]/result['inputs'][0])*12.
                if radius>=.0005:
                    svg.circle(point,radius,'none',f'stroke="{FLOW}" stroke-width="1.6"')
        svg.circle(xy(np.zeros(2)),5.2,INK,'stroke="white" stroke-width="2"')
        start = center-185
        svg.rect(start,580,20.*scale,3,INK)
        svg.text(round(start+20.*scale+8),586,'20 m',13,MUTED)
    svg.text(34,618,f'North up   ·   {dz} m contours   ·   60 m selection radius',14,MUTED)
    svg.text(460,618,'Both maps use the same unmodified bed.',14,MUTED)
    svg.path('M35,648h34',stroke=EDGE,width=3,attrs='stroke-dasharray="8 5"')
    svg.text(80,653,'Original edge route',15)
    svg.path('M35,678h34',stroke=RAY,width=3)
    svg.text(80,683,'Downhill route across faces',15)
    svg.circle([52,708],5.,INK)
    svg.text(80,713,'Water and sediment input',15)
    svg.rect(460,641,18,13,FLOW)
    svg.text(490,653,'Wet surface at 120 s',15)
    svg.circle([469,678],6.,FINE)
    svg.text(490,683,'20 µm settled by 360 s',15)
    svg.circle([469,708],6.,'none',f'stroke="{FLOW}" stroke-width="2"')
    svg.text(490,713,'Water leaving each boundary edge',15)
    svg.text(898,198,'Fraction of each input',15,MUTED)
    supply = np.array(result['inputs'])
    exit_share = np.array(result['exit_share'])
    settle = np.r_[0.,np.array(result['final_settled_m3'])/supply[1:]]
    stay = np.array(result['recovery']['stored'])/supply
    for k,(name,y) in enumerate(zip(('Water','20 µm grains','200 µm grains'),(235,302,369))):
        svg.text(898,y,name,15,INK,True)
        svg.text(1246,y,f'{exit_share[k]:.1%} out',15,INK,False,'end')
        x = 898.
        for share,col in [(exit_share[k],FLOW),(settle[k],FINE),(stay[k],STORE)]:
            svg.rect(x,y+11,348.*share,14,col)
            x += 348.*share
    for x,col,name in [(898,FLOW,'Out'),(978,FINE,'Settled'),(1095,STORE,'In water')]:
        svg.rect(x,423,12,12,col)
        svg.text(x+20,435,name,14,MUTED)
    svg.rect(898,465,348,1,'#bdc7c4')
    svg.text(898,502,'Exit distance from forecast',18,INK,True)
    for y,name,key in [(539,'Edge','edge'),(570,'Across faces','planes')]:
        value = result[key+'_error_m']
        label_range = f'{value[0]:.1f}–{value[1]:.1f} m' if value else 'unresolved'
        svg.text(898,y,name,15)
        svg.text(1246,y,label_range,15,INK,True,'end')
    svg.text(898,601,'Bounds weight each exit by volume.',14,MUTED)
    svg.text(898,649,'Largest water level step at 120 s',15)
    svg.text(898,686,f"{result['pulse']['max_contact_gap_m']:.3f} m",26,EDGE,True)
    svg.rect(34,742,1212,1,'#bdc7c4')
    svg.text(34,775,'Each native edge is divided into four. A triangle stores water at one level, so adjacent wet surfaces can disagree.',15,MUTED)
    svg.text(34,803,'Circles scale by volume within each series. Deposit circles mark triangle centers. The pressure model dissipates incoming momentum.',15,MUTED)
    svg.save(work/f'{seed}-{label}.svg')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT)
    p.add_argument('--seed',type=int,choices=SEEDS)
    args = p.parse_args()
    for seed in ((args.seed,) if args.seed else SEEDS):
        for label in ('peakCross','peakProduct'):
            draw(args.work,seed,label)
