"""Draw contours, durations and gauge-day calendars from the retained evidence."""
from xml.sax.saxutils import escape
from argparse import ArgumentParser
from audit import EVIDENCE, HERE, S6, Path, at, fetch, days, math, gzip, json
from windows import summary

INK='#1e3547'
NOTE='#596e7e'
SEA='#20579e'
TEAL='#007767'
CLAY='#b43e20'
PALE='#e9eff2'
GOLD='#fac67e'


class Page:
    def __init__(self,title,subtitle,h):
        self.v=[f'<svg width="1120" height="{h}" viewBox="0 0 1120 {h}" xmlns="http://www.w3.org/2000/svg">',
                f'<title>{escape(title)}</title><desc>{escape(subtitle)}</desc>',
                f'<rect width="1120" height="{h}" fill="white"/><g font-family="DejaVu Sans,Arial,sans-serif">']
        self.text(34,40,title,26,700)
        self.text(34,72,subtitle,16,400,NOTE)

    def text(self,x,y,txt,size=15,weight=400,color=INK,anchor='start'):
        self.v.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
                      f'text-anchor="{anchor}">{escape(str(txt))}</text>')

    def path(self,d,color,width=1.,fill='none',dash='none'):
        self.v.append(f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="{fill}" '
                      f'stroke-linejoin="round" stroke-dasharray="{dash}"/>')

    def dot(self,x,y,r,stroke,fill='none',w=1.):
        self.v.append(f'<circle cx="{x}" cy="{y}" r="{r}" stroke="{stroke}" stroke-width="{w}" fill="{fill}"/>')

    def save(self,path):
        path.write_text('\n'.join(self.v+['</g></svg>'])+'\n')
        assert path.stat().st_size<145000


def lines(points):
    return 'M'+' '.join(f'{x:.2f},{y:.2f}' for x,y in points)


def clipped(points,z):
    a=points[-1]
    poly=[]
    cuts=[]
    for b in points:
        if (a[2]<z)!=(b[2]<z):
            t=(z-a[2])/(b[2]-a[2])
            p=tuple(x+t*(y-x) for x,y in zip(a,b))
            poly.append(p)
            cuts.append(p)
        if b[2]<z:poly.append(b)
        a=b
    return poly,cuts


def disk(page,record,ix,x,y):
    point={int(t):p for t,p in record['vertices'].items()}
    def tx(p):
        return x+2*p[0],y-2*p[1]
    def curve(p):
        return lines([tx(a) for a in p])
    heights=[p[2] for p in point.values()]
    rings=range(min(-30,10*math.floor(min(heights)/10)),max(1,1+10*math.ceil(max(heights)/10)),10)
    shade={v:[] for v in (0,-30)}
    contours={v:[] for v in rings}
    for face in record['faces'].values():
        poly=[point[j] for j in face]
        for h in rings:
            below,seg=clipped(poly,h)
            if below and h in shade:shade[h].append(curve(below)+'Z')
            if len(seg)==2:contours[h].append(curve(seg))
    page.dot(x,y,120,'none','#edf1f2')
    page.v.append(f'<clipPath id="c{ix}"><circle cx="{x}" cy="{y}" r="120"/></clipPath><g clip-path="url(#c{ix})">')
    for h,c in ((0,'#cde7df'),(-30,GOLD)):
        if shade[h]:page.path(''.join(shade[h]),c,.65,c)
    for h,segments in contours.items():
        if not segments:continue
        page.path(''.join(segments),CLAY if h==-30 else '#839ba1',2. if h==-30 else .8)
    page.dot(x,y,80,NOTE)
    p=curve([point[j] for j in record['chain']])
    page.path(p,'white',6)
    page.path(p,SEA,3.)
    page.dot(x,y,5.5,'white',INK,2)
    page.v.append('</g>')
    page.dot(x,y,120,NOTE,w=1.45)


def ground(folder):
    page=Page('Persistent supply and large drops occur in different places',
      'Native triangular bed within 60 m of each gauge. The inner circle marks 40 m. All four maps use the same scale.',770)
    for col,s in enumerate((281115,321492)):
        left=34+col*544
        page.text(left,113,f'Island {s}',19,700)
        wins=json.loads(gzip.decompress((folder/f'{s}-windows.json.gz').read_bytes()))
        records=at(folder,s,'bounds')
        reference=at(S6,s,'duration')
        report,ids=summary(folder,s)
        for j,v in enumerate(ids):
            row=records[v]
            x=left+126
            y=260+270*j
            disk(page,wins[str(v)],v,x,y)
            a=x+150
            page.text(a,y-76,'Newly above 30 L/s' if not j else 'Annual launch leader',18,700)
            page.text(a,y-49,f'Vertex {v}',15,400,NOTE)
            page.text(a,y-10,f'{reference[v]["s2_30"]} / 335 days',21,700,TEAL if not j else CLAY)
            page.text(a,y+13,'at or above 30 L/s in S2',14,400,NOTE)
            page.text(a,y+51,'Largest bed loss',15,700)
            page.text(a,y+77,f'{float(row["loss60"]):.2f} m within 60 m',16,400)
    page.path('M560 98 V650','#d3dce0')
    page.path('M34 395 H1086','#d3dce0')
    page.dot(43,693,7,INK,INK)
    page.text(60,698,'Gauge')
    page.path('M158 693 H194',SEA,3.)
    page.text(205,698,'Routed path')
    page.path('M355 693 H391','#839ba1',1.)
    page.text(402,698,'10 m contours')
    page.dot(580,693,8,'#839ba1','#cde7df')
    page.text(598,698,'Below gauge')
    page.dot(794,693,8,CLAY,GOLD)
    page.text(812,698,'At least 30 m below gauge')
    page.text(34,743,'Top row shows the largest nearby bed loss among all 1,044 additions, one maximum per island. Relief alone cannot show a free fall.',15,400,NOTE)
    page.save(folder/'terrain.svg')


def temporal(folder):
    page=Page('Even the best supplied large drops have long gaps',
      'Each curve gives the most qualifying days among gauges with at least the indicated loss. The bed is unchanged.',690)
    for col,seed in enumerate((281115,321492)):
        off=85+col*540
        X=lambda v:off+v*5.45
        Y=lambda v:399-235*v/335.
        page.text(off-45,119,str(seed),19,700)
        for value in (0,100,200,300,335):
            page.text(off-10,round(Y(value)+4),value,13,400,NOTE,'end')
            page.path(f'M{off} {Y(value):.1f}H{X(80)}','#d3dce0')
        for v in (0,15,30,45,60,75):
            page.text(X(v),420,v,14,400,INK,'middle')
        page.text(off+210,447,'Minimum loss (m)',15,400,INK,'middle')
        page.text(off-48,148,'Days',14,700,NOTE)
        page.path(f'M{X(30)} {Y(335)}V399',CLAY,1.4,dash='4 4')
        origins=at(folder,seed,'origin')
        records=at(S6,seed,'duration')
        for k,color in (('d40',TEAL),('d1',SEA)):
            data=sorted([(float(row[k]),int(records[v]['s2_30'])) for v,row in origins.items() if row[k]],reverse=True)
            last=-1
            line=[]
            for drop,n in data:
                if drop<0:break
                if n>last:
                    if last>=0 and drop<80:line.append((X(drop),Y(last)))
                    line.append((X(min(80,drop)),Y(n)))
                    last=n
            line.append((X(0),Y(last)))
            page.path(lines(line),color,2.6)
            peak=max(n for d,n in data if d>=30)
            page.dot(X(30),Y(peak),4.,color,color)
            page.text(X(30)+(-42 if col and k=='d1' else 11),round(Y(peak)-8),peak,14,700,color)
        page.text(off+261,190,'At 40 m',15,700,TEAL)
        page.text(off+261,216,'One edge',15,700,SEA)
        _,ids=summary(folder,seed)
        v=ids[1]
        entry=at(folder,seed,'stations')[v]
        page.text(off-46,492,f'Annual leader {v}',17,700)
        for j,key in enumerate(('s1','s2')):
            y=510+32*j
            W=436/335
            page.text(off-12,y+14,key.upper(),14,700,INK,'end')
            page.path(f'M{off} {y}h436v20h-436Z',PALE,0.,PALE)
            bits=days(entry,key)
            strips=[]
            for day in sorted(bits):
                x=off+(day-30)*W
                strips.append(f'M{x:.2f} {y}h{W:.3f}v20h-{W:.3f}Z')
            page.path(''.join(strips),TEAL,.1,TEAL)
        for d in (30,100,200,300,364):
            page.text(round(off+(d-30+.5)*W),586,d,13,400,NOTE,'middle')
        page.text(off+210,610,'Day of modeled year',14,400,INK,'middle')
    page.dot(46,651,7,TEAL,TEAL)
    page.text(64,656,'At least 30 L/s',15)
    page.dot(266,651,7,'#c9d5dd',PALE)
    page.text(284,656,'Below 30 L/s',15)
    page.text(515,656,'The curves use S2. The calendars compare both supply runs.',15,400,NOTE)
    page.save(folder/'duration.svg')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--folder',type=Path,default=EVIDENCE)
    args=p.parse_args()
    ground(args.folder)
    temporal(args.folder)
