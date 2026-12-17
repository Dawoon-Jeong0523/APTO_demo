"""Drive local Firefox via its loopback-only Marionette interface in a private disposable profile."""
import base64,json,os,shutil,socket,subprocess,sys,tempfile,time
from pathlib import Path
import numpy as np

page=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
def wait(check,timeout=120):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if check():return
        time.sleep(.25)
    raise RuntimeError("Browser wait expired")
def read():
    raw=b''
    while not raw.endswith(b':'):
        c=stream.read(1)
        if not c:raise EOFError('Marionette closed')
        raw+=c
    return json.loads(stream.read(int(raw[:-1])))
counter=0
def command(key,**arguments):
    global counter
    counter+=1
    data=json.dumps([0,counter,'WebDriver:'+key,arguments]).encode()
    sock.sendall(str(len(data)).encode()+b':'+data)
    _,idx,err,val=read()
    if err or idx!=counter:raise RuntimeError(str(err)[:500])
    return val.get('value',val) if isinstance(val,dict) else val
def js(code):
    return command('ExecuteScript',script=code,args=[],newSandbox=True,sandbox=None,line=1,filename='offline-review')
def assert_loaded():
    def loaded():
        res=js('return [document.querySelector("#error")?.textContent,document.querySelector("#charts")?.getAttribute("aria-busy")==="false"?document.querySelectorAll("#charts section").length:0]')
        if res[0]:raise RuntimeError(res[0])
        return res[1]==2
    wait(loaded)
def select(ident,value):
    js("const e=document.getElementById('"+ident+"');e.value="+json.dumps(str(value))+"; e.dispatchEvent(new Event('change',{bubbles:true}));")
    time.sleep(.25);assert_loaded()
def click(selector):
    js("document.querySelector("+json.dumps(selector)+").click()")
    time.sleep(.1)
checks=[]
def verify(name,ok):
    checks.append(dict(check=name,passed=bool(ok)))
    (out/'browser.json').write_text(json.dumps(checks,indent=1))
    if not ok:raise AssertionError(name)
with tempfile.TemporaryDirectory() as tmp:
    with socket.socket() as reserve:
        reserve.bind(('127.0.0.1',0));port=reserve.getsockname()[1]
    prefs={'marionette.port':port,'app.update.enabled':False,'network.proxy.type':1,
           'network.proxy.http':'127.0.0.1','network.proxy.http_port':1,'network.proxy.ssl':'127.0.0.1',
           'network.proxy.ssl_port':1,'network.captive-portal-service.enabled':False,'network.dns.disablePrefetch':True,
           'browser.shell.checkDefaultBrowser':False,'browser.startup.page':0,'network.connectivity-service.enabled':False,
           'datareporting.healthreport.uploadEnabled':False,'toolkit.telemetry.enabled':False}
    Path(tmp,'user.js').write_text('\n'.join('user_pref('+json.dumps(k)+','+json.dumps(v)+');' for k,v in prefs.items()))
    exe=os.environ.get('FIREFOX','firefox')
    proc=subprocess.Popen([exe,'--headless','--no-remote','--profile',tmp,'--marionette','about:blank'],
        stdout=open(out/'firefox.log','w'),stderr=subprocess.STDOUT,start_new_session=True)
    try:
        def connected():
            global sock
            try:sock=socket.create_connection(('127.0.0.1',port),timeout=240);return True
            except OSError:return False
        wait(connected,60)
        stream=sock.makefile('rb')
        read();session=command('NewSession',capabilities={'alwaysMatch':{}})
        print('Firefox version',(session or {}).get('capabilities',{}).get('browserVersion','unknown'),flush=True)
        command('Navigate',url=page.as_uri());assert_loaded()
        private=js('return document.getElementById("status").classList.contains("real")')
        verify('status',private==('private' in page.parts))
        for w in (1420,390):
            command('SetWindowRect',width=w,height=980)
            (out/f'view_{w}.png').write_bytes(base64.b64decode(command('TakeScreenshot',full=False)))
            verify('width '+str(w),js("return document.documentElement.scrollWidth<=innerWidth+2"))
        for path in 'BXMJ':
            click('[data-path="'+path+'"]')
            verify('path '+path,js("return document.querySelector('#paths [aria-pressed=true]').dataset.path")==path)
        for v in ['fixed','flexible']:select('market',v)
        for d in ['out','in']:select('direction',d)
        select('comparison','evolution');select('layer','one')
        text=js("return document.querySelector('#network .kpi').innerText")
        click('#countries input:checked')
        verify('panel invariance',text==js("return document.querySelector('#network .kpi').innerText"))
        click('#rca');click('#reset');time.sleep(1);assert_loaded()
        if not private or js('return Array.from(document.querySelectorAll("#products option"),e=>e.value).includes("854232")'):
            select('product','854232');select('focus','JP');click('#reset');time.sleep(1);assert_loaded()
        verify('reset',js("return document.getElementById('focus').value==='KR' && document.getElementById('product').value==='903141'"))
        if private:
            inventory=json.loads((page.parent/'contents.json').read_text())
            count=js("return document.querySelectorAll('#products option').length")
            verify('product coverage',len(inventory['products'])==count==(1 if page.parents[1].name=='smoke' else 103))
            folder=page.parents[1]/'KR_903141/flexible'
            with np.load(folder/'J5.npz') as a:
                ci=js("return Array.from(document.getElementById('focus').options,e=>e.value).indexOf('KR')")
                # The catalogue order is recorded in the input manifest and may differ from the visible subset.
                meta=json.loads((page.parents[1]/'V202601/inputs.json').read_text())
                pi=list(meta['basket']).index('903141')
                dollars=js("return Array.from(document.querySelectorAll('#charts section'),s=>s.querySelector('tr.selected td:nth-child(3)').textContent.replace(/[^0-9]/g,''))")
                verify('displayed annual USD',len(dollars)==2 and all(abs(float(v)-f)<=.51 for v,f in zip(dollars,a['point'][:,pi,ci])))
        verify('no external requests',js("return !performance.getEntriesByType('resource').some(x=>/^https?:/.test(x.name))"))
    finally:
        proc.terminate()
        try:proc.wait(12)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
