"""Plot the paired 281115 prefix. Only compressed, published tables are used."""
import csv,gzip,json,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT=Path(__file__).resolve().parent
D=ROOT/'journey'

def table(path):
    with gzip.open(path,'rt') as f:return list(csv.DictReader(f))

def plot(dest):
    ar=table(D/'shared.csv.gz')
    def select(k,metric):
        rows=[r for r in ar if r['method']==k]
        assert all(j==int(r['step']) for j,r in enumerate(rows,1))
        return np.array([float(x[metric]) for x in rows])
    steps=len(select('C13_0','end_advance'))
    x=np.arange(1,steps+1)
    assert steps==json.loads((D/'281115-stages.json').read_bytes())['comparisons']['281115-builds']['common']
    assert len(ar)==steps*6
    bg='#fcfaf4';dark='#183542';red='#ad4145';blue='#126e81';ochre='#9c6510'
    plt.rcParams.update({'font.size':9,'text.color':dark,'xtick.color':dark,'ytick.color':dark,
                         'axes.facecolor':bg,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
                         'axes.edgecolor':'#b4bdba','axes.titleweight':'bold','axes.titlecolor':dark})
    fig,axes=plt.subplots(3,1,figsize=(10,9.1),height_ratios=[1,1,.94],facecolor=bg)
    fig.subplots_adjust(left=.098,right=.955,bottom=.109,top=.81,hspace=.68)
    fig.text(.06,.946,'What survives the next process?',fontsize=23,family='serif')
    fig.text(.06,.908,'ISLAND 281115    /    25,000 YEARS PER STEP    /    120 m MESH     /    FIRST STAGE INCOMPLETE',fontsize=9,color=blue)
    for a in axes:
        a.grid(axis='y',lw=.6,color='#dee1d9')
        a.set_axisbelow(True)
        a.set_xlim(0,steps)
        a.set_xticks([0,50,100,150,200,250,steps])
        a.tick_params(length=0,pad=5)
    a=axes[0]
    a.set_title('01    Largest elevation difference between builds, m     ·     logarithmic scale',loc='left',pad=23)
    for label,c,path in [('C2',ochre,ROOT/'layer_compare/C20_C21.csv.gz'),('C2 with C7',blue,ROOT/'layer_compare/C70_C71.csv.gz'),('C13',red,D/'281115-builds.csv.gz')]:
        rows=table(path)[:steps+1]
        assert len(rows)==steps+1 and all(i==int(r['step']) for i,r in enumerate(rows))
        values=np.array([float(r['peak_m']) for r in rows])
        a.plot(np.arange(steps+1),np.where(values>0,values,np.nan),c=c,lw=1.35,label=label)
    a.set_yscale('log')
    a.set_ylim(1e-15,2e3);a.set_yticks([1e-14,1e-9,1e-4,1.,1e3])
    a.axhline(1.,ls='--',lw=.7,c=dark)
    a=axes[1]
    a.set_title('02    Flow-weighted share on links ending more than 8 cm uphill     ·     mean across two builds',loc='left',pad=23)
    for key,m,color,label in [('C13','end_advance',blue,'C13, end of step'),('C2','post_channel',ochre,'C2, after channels'),('C13','post_channel',red,'C13, after channels')]:
        vals=(select(key+'_0',m)+select(key+'_1',m))*.5
        a.plot(x,vals,c=color,lw=1.10,label=label)
    a.set_yscale('asinh',linear_width=.0001)
    a.set_ylim(0,1.05)
    a.set_yticks([0,.0001,.001,.01,.1,1.],labels=['0','0.01%','0.1%','1%','10%','100%'])
    a=axes[2]
    a.set_title('03    Largest new uphill bed difference immediately after the C13 channel step, m',loc='left',pad=23)
    for j,(label,c) in enumerate([('Native host',blue),('Portable host',red)]):
        with gzip.open(D/f'281115-{j}.jsonl.gz','rt') as f:raw=[json.loads(l) for l in f][:steps]
        z=np.array([r['exposure_m'] for r in raw])
        assert all(raw[i]['reverse']==select_arr for i,select_arr in enumerate(select('C13_'+str(j),'post_channel')))
        a.vlines(x+.28*(2*j-1),0,z,lw=.94,color=c,label=label)
        k=z.argmax()
        a.text(x[k]-3,z[k]+2,f'{z[k]:.1f} m',ha='right',fontsize=9,color=c)
    a.set_ylim(0,97)
    for a in axes:a.legend(loc='lower left',bbox_to_anchor=(0,1.006),ncol=3,frameon=False,fontsize=8.7,borderaxespad=0)
    fig.text(.526,.06,'Completed step along the common history',ha='center',fontsize=10)
    fig.text(.06,.018,'Zeros are omitted on the logarithmic plot. Panel 2 uses inverse hyperbolic sine spacing so small values and zeros remain visible.',fontsize=8.1)
    fig.savefig(dest,dpi=147)
    plt.close(fig)

if __name__=='__main__':plot(Path(sys.argv[1]))
