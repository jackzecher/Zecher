"""Run C2 plus the single C7 change on a fresh 332-step stage one."""
import sys,json,ctypes as ct,hashlib
from pathlib import Path
import history
from capture import KEYS


def run(build,ref,linear,changed,work,draw,steps=332,seed=281115):
    old=history.setup
    lib=changed/f'column{draw}.so'
    records=[]
    def adjust(root,reference,d):
        np,form,folder=old(root,reference,d)
        call=ct.CDLL(str(lib.resolve())).fluvial13
        def fluv(n,*args):
            result=call(n,*args)
            book=np.ctypeslib.as_array(ct.cast(args[KEYS.index('book')],ct.POINTER(ct.c_double)),shape=(8,))
            assert result<12 and book[5]==0
            records.append(dict(step=len(records)+1,passes=result,solid=book.tolist()))
            return result
        form.lib.fluvial13=fluv
        return np,form,folder
    history.setup=adjust
    try:history.run(build,ref,work,linear,draw,seed,'original',1,steps)
    finally:
        history.setup=old
        if (work/'setup.json').exists():
            setup=work/'setup.json'
            a=json.loads(setup.read_text())
            a['column']=hashlib.sha256(lib.read_bytes()).hexdigest()
            a['operator']='C7'
            setup.write_text(json.dumps(a)+'\n')
            (work/'calls.json').write_text(json.dumps(records,allow_nan=False)+'\n')
    assert len(records)==steps

if __name__=='__main__':run(*map(Path,sys.argv[1:6]),*map(int,sys.argv[6:]))
