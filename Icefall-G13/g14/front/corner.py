"""Geometrically scaled detail of the first dry unit-square admission."""
from pathlib import Path
from math import sqrt
from argparse import ArgumentParser

OUT=Path(__file__).resolve().parent/'evidence'


def diagram(path):
    a=.05*sqrt(6.*9.80665*((1.+.001)-1.))
    b=a/sqrt(2.)
    fraction=a*b/(2.*b+a+a*b)
    shapes=[]
    def label(x,y,text,size=17,fill='#20354a',weight=400,anchor='start'):
        shapes.append(f'<text x="{x}" y="{y}" fill="{fill}" text-anchor="{anchor}" '
                      f'font-size="{size}" font-weight="{weight}">{text}</text>')
    def line(points,color,width=1.8,dash='none'):
        x=' '.join(f'{a:.2f},{b:.2f}' for a,b in points)
        shapes.append(f'<polyline points="{x}" stroke="{color}" fill="none" stroke-width="{width}" '
                      f'stroke-dasharray="{dash}"/>')
    def fill(points,color):
        x=' '.join(f'{a:.2f},{b:.2f}' for a,b in points)
        shapes.append(f'<polygon points="{x}" fill="{color}"/>')
    def dot(x,y):
        shapes.append(f'<circle cx="{x}" cy="{y}" r="4.5" fill="#941c5c"/>')
    label(42,40,'A dry triangle receives water through one shared corner',25,weight=700)
    label(42,70,'Initially dry ground rises to the right. The entire supply enters along the marked side.',16,'#546a7c')
    for right,span in [(355.,1.),(850.,.016)]:
        top=132.
        side=274.
        bottom=top+side
        x=right-side
        u=side/span
        high=(right,top)
        low=(right,bottom)
        end=(right-a*u,top)
        seam=(right-b*u,top+b*u)
        lower=(right-u*(a-(a-b)*(1.-span)/(1.-b)),bottom)
        fill([(x,top),high,low,(x,bottom)],'#eceeeb')
        fill([high,low,lower,seam],'#8dcedb')
        fill([end,high,seam],'#f8b084')
        line([(x,bottom),high],'#365b70',1.8,'7 4')
        line([(x,top),high],'#607585')
        line([low,high],'#941c5c',5.)
        dot(*high)
        if span==1.:
            line([(x,top),(x,bottom),low],'#607585')
            dot(*low)
            label(x,110,'One metre square',17,weight=700)
            label(128,222,'B',27,weight=700)
            label(266,355,'A',27,weight=700)
            label(215,437,'High side on the right',15,'#546a7c',anchor='middle')
            line([(339,148),(339,120),(367,120),(367,148),(339,148)],'#ce5f2e')
            line([(367,120),(566,132)],'#a0acb3',1.6,'4 4')
            line([(367,148),(566,406)],'#a0acb3',1.6,'4 4')
            label(374,176,'Inlet',15,'#941c5c',700)
        else:
            label(x,110,'Upper corner, 16 mm wide',17,weight=700)
            label(620,167,'B',23,weight=700)
            label(716,189,f'{100.*fraction:.3f}%',17,'#75351e',700,'middle')
            label(752,337,'A',23,weight=700)
            label(737,369,'99.646%',17,'#174a66',700)
            label(713,437,'Share of admitted volume',15,'#546a7c',anchor='middle')
    line([(64,476),(102,476)],'#365b70',1.8,'7 4')
    label(115,482,'Diagonal with zero measured transfer',15)
    fill([(494,466),(514,466),(514,482),(494,482)],'#f8b084')
    label(525,482,'Wet in B',15)
    fill([(630,466),(650,466),(650,482),(630,482)],'#8dcedb')
    label(661,482,'Wet in A',15)
    fill([(760,466),(780,466),(780,482),(760,482)],'#eceeeb')
    label(791,482,'Dry',15)
    content='\n'.join(shapes)
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 511" width="920" height="511">\n'
                    '<title>Measured entry and geometric storage on opposite sides of a diagonal</title>\n'
                    '<rect width="920" height="511" fill="white"/>\n'
                    '<g font-family="DejaVu Sans,Arial,sans-serif">\n'+content+'\n</g>\n</svg>\n')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=OUT)
    diagram(p.parse_args().evidence/'corner.svg')
