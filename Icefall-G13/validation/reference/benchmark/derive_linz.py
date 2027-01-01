"""Reconstruct fine comparison summary. Retain each sampled square, including rejections."""
from evaluate import ROOT, fine_summary,fine_metrics
from fetch_refs import tile_squares,LINZ
import json,numpy as np
def main():
    squares=[]
    for x,y,z in tile_squares():
        row=fine_metrics(z)
        squares.append({'x':x,'y':y,**row})
        # For blind review, only complete 360x360 m central subwindows. No inpainting.
        if np.isfinite(z[120:480,120:480]).all():
            np.save(ROOT/'cache'/f'patch_{x}_{y}.npy',z[120:480,120:480])
    data={'tile':LINZ,'summary':fine_summary(squares),'squares':squares}
    (ROOT/'linz.json').write_text(json.dumps(data,indent=2)+'\n')
    print('LINZ squares',len(squares),'accepted',sum(x['accepted'] for x in squares),'summary',data['summary'])
if __name__=='__main__': main()
