"""Small standalone vector figures from the measured and reduced records."""
from argparse import ArgumentParser
from math import log10
from pathlib import Path
from html import escape
import json
from cases import OUT,SOURCE,read

INK='#1f3548'
GRAY='#5e7382'
TEAL='#05776e'
RED='#ac3c29'
BLUE='#315e94'
LINE='#d7e0e6'


class Canvas:
    def __init__(self,name,heading,description):
        self.name=name
        self.items=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="525" viewBox="0 0 1120 525">',
                    '<rect fill="white" width="1120" height="525"/>','<title>'+escape(heading)+'</title>',
                    '<desc>'+escape(description)+'</desc>','<g font-family="DejaVu Sans,Arial,sans-serif">']
        self.text(40,40,heading,27,700)
        self.text(40,73,description,16,400,GRAY)

    def text(self,x,y,label,size=15,weight=400,color=INK,anchor='start'):
        self.items.append(f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size}" '
                          f'font-weight="{weight}" fill="{color}">{escape(label)}</text>')

    def path(self,points,color=LINE,width=1.,dash='none',fill='none'):
        key=' '.join(f'{x:.4f},{y:.4f}' for x,y in points)
        self.items.append(f'<polyline points="{key}" stroke="{color}" stroke-width="{width}" '
                          f'stroke-dasharray="{dash}" stroke-linejoin="round" fill="{fill}"/>')

    def dot(self,x,y,color,r=4.,fill=None):
        self.items.append(f'<circle cx="{x:.4f}" cy="{y:.4f}" r="{r:g}" fill="{fill or color}" '
                          f'stroke="{color}" stroke-width="2"/>')

    def close(self,folder):
        self.items.append('</g></svg>')
        (folder/(self.name+'.svg')).write_text('\n'.join(self.items)+'\n')


def curve(canvas,points,color):
    canvas.path(points,color,width=3.)
    for x,y in points:
        canvas.dot(x,y,color,r=3.8)


def powers(n):
    return '10'+str(n).translate(str.maketrans('-0123456789','⁻⁰¹²³⁴⁵⁶⁷⁸⁹'))


def trend(folder):
    s=Canvas('limits','As the gap closes, the energy difference shrinks',
             'Absolute differences are plotted on logarithmic scales. Smaller gaps are to the right.')
    real=read(folder/'approach.csv.gz')
    joint=read(folder/'simultaneous.csv.gz')
    for offset,title,original,color,records,k in [
        (89,'A    Potential difference at 594006 (m⁴)','original',RED,real,'remaining'),
        (643,'B    Directional slope mismatch (m⁴)','plain',BLUE,joint,'potential_defect')]:
        s.text(offset-50,121,title,19,700)
        x=lambda e:offset+410.*(-e-2.)/10.
        y=lambda e:160.-245.*e/14.
        for t in [0,-4,-8,-12,-14]:
            s.path([(offset-3,y(t)),(offset+415,y(t))],LINE)
            s.text(offset-10,y(t)+5,powers(t),14,anchor='end')
        for t in (-2,-4,-6,-8,-10,-12):
            s.text(x(t),431,powers(t),14,anchor='middle')
        s.text(offset+205,458,'Gap from full reach',15,anchor='middle')
        for mode,hue in [(original,color),('primary',TEAL)]:
            p=[r for r in records if r['mode']==mode and float(r['gap']) and r.get('case','25')=='25']
            points=[(x(log10(float(v['gap']))),y(log10(abs(float(v[k]))))) for v in p]
            curve(s,points,hue)
        s.text(offset+108,166,'Original switch' if original=='original' else 'Plain blend and original',15,700,color)
        s.text(offset+188,264,'Geometric blend',15,700,TEAL)
    s.text(40,502,'A uses the 25 ms state at fixed corner volumes. B compares the joint derivative with the sum of axial derivatives.',15,400,GRAY)
    s.close(folder)


def peak(folder):
    s=Canvas('motion','A smoother transition starts from higher potential',
             'Pond 594006    /    Triangle 50    /    Day 268    /    The same seven recorded states at the 25 ms clock')
    s.text(43,117,'A    Where the correction is highest',19,700)
    s.text(568,117,'B    Potential on this triangle (m⁴)',19,700)
    sample=next(r for r in json.loads((SOURCE/'spot.json').read_text())['records'] if '-25-' in r['key'])
    step=[v for v in read(folder/'events.csv.gz') if v['clock']=='25']
    scale=12.
    transform=lambda x,y:(437.+scale*x,429.-scale*y)
    points=[transform(x,y) for x,y,z in sample['xyz']]
    heights=[z for x,y,z in sample['xyz']]
    s.path(points+points[:1],INK,1.9,fill='#ebf1f3')
    for level in (20.,22.,24.,26.,28.,30.):
        locations=[]
        for i in range(3):
            j=(i+1)%3
            if min(heights[i],heights[j])<level<max(heights[i],heights[j]):
                w=(level-heights[i])/(heights[j]-heights[i])
                locations.append(tuple((1.-w)*a+w*b for a,b in zip(points[i],points[j])))
        if len(locations)==2:
            s.path(locations,'#9fafba',1.1)
    for p in points:
        s.dot(*p,INK,2.6)
    s.text(399,148,'18.14 m',14)
    s.text(85,287,'31.22 m',14)
    s.text(447,436,'25.82 m',14)
    def position(row):
        v=[float(row[f'peak_{a}']) for a in 'xyz']
        return tuple(sum(a*b for a,b in zip(v,l)) for l in zip(*points))
    history={m:[r for r in step if r['mode']==m] for m in ['original','primary']}
    before=position(history['original'][2])
    after=position(history['original'][3])
    new=position(history['primary'][3])
    s.path([before,after],RED,2.3,'6 4')
    s.dot(*before,RED,5)
    s.dot(*after,RED,4.5)
    s.dot(*new,TEAL,10.,'none')
    s.path([before,(317,149),(263,149)],RED,1.5)
    s.text(252,154,'Old, before contact',14,700,RED,'end')
    s.path([(new[0]+10,new[1]),(409,new[1]),(428,242)],TEAL,1.5)
    s.text(417,217,'New, both',14,700,TEAL)
    s.text(417,237,'states',14,700,TEAL)
    s.path([after,(312,343),(246,343)],RED,1.5)
    s.text(232,348,'Old, at contact',14,700,RED,'end')
    s.path([(75,413),(75,421),(75+5*scale,421),(75+5*scale,413)],INK,2.1)
    s.text(75+2.5*scale,445,'5 m',14,anchor='middle')
    x=lambda a:646.+(a+3)*67.
    y=lambda p:406.-(p-2.95)*3000.
    for val in [2.96,2.98,3.,3.02]:
        s.path([(640,y(val)),(1055,y(val))])
        s.text(632,y(val)+5,f'{val:.2f}',14,anchor='end')
    s.path([(x(0),157),(x(0),406)],'#8ea1af',1.3,'5 5')
    for offset in range(-3,4):
        s.text(x(offset),431,str(offset).replace('-','−'),14,anchor='middle')
    s.text(844,460,'Update relative to full reach',15,anchor='middle')
    for mode,color in [('original',RED),('primary',TEAL)]:
        p=[(x(int(r['relative'])),y(float(r['potential']))) for r in history[mode]]
        curve(s,p,color)
    s.text(650,152,'Geometric blend',15,700,TEAL)
    s.text(640,358,'Original switch',15,700,RED)
    s.text(40,501,'Contours in A are 2 m apart vertically. Before and after the switch, the new positions are less than a pixel apart.',15,400,GRAY)
    s.close(folder)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=OUT)
    folder=p.parse_args().evidence
    trend(folder)
    peak(folder)
