"""Browser replay and independent precision checks on both development islands."""
import hashlib,json,os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def run(folder):
    path=folder/'Icefall-Formation-Replay.html'
    url=path.resolve().as_uri()
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert json.loads((folder/'archive.json').read_bytes())['app']==digest
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM'),args=['--disable-dev-shm-usage'])
        report=dict(app=digest,browser=b.version,runs=[])
        for w,h in ((1380,1040),(390,844),(320,680)):
            t=b.new_page(viewport={'width':w,'height':h},offline=True,is_mobile=w<800,has_touch=w<800)
            t.set_default_timeout(120000)
            errors=[]
            t.on('pageerror',lambda e:errors.append(str(e)))
            t.on('request',lambda r:None if r.url.split('#')[0]==url else errors.append(r.url[:100]))
            t.goto(url,timeout=120000)
            def wait():
                t.wait_for_function("document.body.dataset.ready==='1'||document.querySelector('#error').textContent.length>0")
                assert not errors and not t.inner_text('#error'),(errors,t.inner_text('#error'))
                assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
            wait()
            t.screenshot(path=folder/f'{w}-open.jpg',quality=92,full_page=True)
            print(w,'open',flush=True)
            t.click('#diff');wait()
            t.click('#scale');wait()
            t.click('#a',position={'x':w//5,'y':w//6})
            ix=t.evaluate("locked")
            assert ix is not None
            t.click('#prev');wait()
            assert t.evaluate('locked')==ix
            t.click('#pin')
            assert t.evaluate('locked===null')
            t.click('#run');t.wait_for_function("!playing")
            wait()
            t.select_option('#seed','321492');wait()
            t.screenshot(path=folder/f'{w}-difference.jpg',quality=92,full_page=True)
            t.click('#rel');wait()
            t.click('#chart');wait()
            assert 130<t.evaluate('current.step.step')<200
            t.click('#scale');wait()
            a=t.evaluate("""async () => {
                let tested=0,peakErr=0,localErr=0;
                for (let name of ['281115','321492']){
                    $('seed').value=name;
                    const m=db[name];
                    for (let key of Object.keys(m.stats)){
                        $('pair').value=key;
                        for(let i of [0,10,m.frames.length-1]){
                            await setFrame(i);
                            if($('error').textContent)throw Error($('error').textContent);
                            let mx=0, arg=current.stat[2];
                            const {v,w,stat}=current;
                            for(let j=0;j<m.n;j++)mx=Math.max(mx,Math.abs(w[j]-v[j]));
                            peakErr=Math.max(peakErr,Math.abs(stat[1]-mx));
                            localErr=Math.max(localErr,Math.abs(stat[1]-Math.abs(w[arg]-v[arg])));
                            tested++
                        }
                    }
                }
                return {tested,peakErr,localErr}
            }""")
            assert max(a['peakErr'],a['localErr'])<.100001
            wait()
            report['runs'].append(dict(width=w,height=h,**a))
            print(report['runs'][-1],flush=True)
            t.close()
        b.close()
    (folder/'test.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':run(Path(sys.argv[1]))

