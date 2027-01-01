"""Remeasure the only four records consuming viewer trajectories. All other rows are
on unchanged native snapshots. Require an exact replay of the earlier observer first.
"""
import csv,sys,json,shutil,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from inventory import flow_evidence,display_table,EXPECTED
base=Path('evidence')
out=base/'controls'
rows=list(csv.DictReader((base/'inventory.csv').open()))
proof={}
for s in ['281115','321492']:
    src=base/'flow'/(s+'-drops.json')
    dst=out/src.name
    orig=flow_evidence(src);new=flow_evidence(dst)
    assert set(orig)==set(new)=={'64','65','77','86'}
    subset=[r for r in rows if r['island']==s]
    assert [r['id'] for r in subset]==EXPECTED
    for row in subset:
        assert row['verdict']=='UNVERIFIED' and row['snapshot_scope']=='present'
        k=row['id']
        if k in new:
            assert orig[k]==(row['evidence_status'],row['observation'])
            row['evidence_status'],row['observation']=new[k]
    proof[s]=dict(input_file=dst.as_posix(),input_sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),original_replayed=sorted(orig),native_rows_retained=len(subset)-len(new))
with (out/'inventory.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys())
 w.writeheader();w.writerows(rows)
shutil.copyfile(base/'inventory-sites.csv',out/'inventory-sites.csv')
display_table(out/'inventory.csv',out/'inventory.md')
(out/'inventory-replay.json').write_text(json.dumps(proof,indent=2))
print(proof)
