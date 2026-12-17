"""Private, air-gapped data packaging. Only synthetic inputs are stored under websrc."""
import base64,gzip,json,sys,os
import numpy as np
import pandas as pd
from pathlib import Path
from inputs import RUN,CFG,basket,NEW,REF,read_axes,load,save
from networks import T,basis,baseline,pathset,saved,sourcing,observed
from core import ratio

def clean(obj):
    if isinstance(obj,np.ndarray):
        if obj.dtype.kind=='f' and not np.isfinite(obj).all():
            return np.where(np.isfinite(obj),obj,None).tolist()
        return obj.tolist()
    if isinstance(obj,np.generic):return clean(obj.item())
    if isinstance(obj,float) and not np.isfinite(obj):return None
    if isinstance(obj,dict):return {k:clean(v) for k,v in obj.items()}
    if isinstance(obj,(list,tuple)):return [clean(v) for v in obj]
    return obj
def encode(obj):
    data=json.dumps(clean(obj),separators=(',',':'),allow_nan=False).encode()
    return base64.b64encode(gzip.compress(data,compresslevel=2,mtime=0)).decode('ascii')

def record(t,p,y,bounds=None):
    r=dict(year=y,x=t['point'][0,p],m=t['point'][1,p],
           rx=t['rx'][p],rm=t['rm'][p],d=t['density'][p],threshold=t['threshold'][p],
           supply=t['supply'][p],need=t['need'][p],L=t['L'][p],known=t['known'][p],G=t['G'],unknown=t['unknown'])
    if bounds is not None:r.update(bounds={'x':bounds[:,0,p].T,'m':bounds[:,1,p].T},calibrated=False)
    return r

def build(F,smoke):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'websrc'))
    import build as htmlbuild
    base=basis(T,F);cc=base['cc'];goods=list(basket());ai=base['ai']
    cases=CFG['cases'][:1 if smoke else 2]
    shown=[goods.index(cases[0][1])] if smoke else list(range(len(goods)))
    app=dict(year=T,release=NEW,countries=cc,products={goods[p]:basket()[goods[p]] for p in shown},
             methods="Forecast origin 2024. Release 22 January 2026. Expanding windows use revised history. Non-basket trade stays fixed. The precomputed grid supports two paired shock profiles. The 3-, 5- and 8-year settings vary partner history. Role thresholds use all merchandise. Individual supplier links retain ineligible suppliers. Intervals are descriptive where calibration is sparse.",
             baselines={},runs=[],net={},history={})
    cache=[[] for p in goods]
    for y in range(2007,T+1):
        with np.load(RUN/NEW/f'activity_{y}.npz') as r:rx=r['rx'];rm=r['rm']
        m=F[y-2007].sum(1);x=F[y-2007].sum(2)
        if y>T-3:
            z=observed(y,F[y-2007]);z['point']=np.stack((x,m))
        for p in shown:
            if y>T-3:
                state=record(z,p,y);state['shares']=z['shares'][p]
            else:state=dict(year=y,x=x[p],m=m[p],rx=rx[p],rm=rm[p])
            cache[p].append(state)
    app['previous']=encode([saved(RUN/NEW/f'network_{y}.npz')['E'] for y in range(T-2,T+1)])
    app['history']={goods[p]:encode(cache[p]) for p in shown}
    for w in [3,5,8]:
        B=baseline(base,window=w)
        lag=baseline(base,mode='lagged')
        pri=sourcing(base['recent'],window=w)
        app['net'][str(w)]=encode([dict(E=t['E'],sensitive=np.sign(np.round(t['E']-base['observed']['E'],12))!=
            np.sign(np.round(s['E']-base['observed']['E'],12))) for t,s in zip(B,lag)])
        for p in shown:
            app['baselines'][goods[p]+'.'+str(w)]=encode(dict(prior=pri[p],B=[
                record(t,p,T+h+1,base['pair'][h]['interval']) for h,t in enumerate(B)]))
        for country,code in cases:
            c,p=cc.index(country),goods.index(code)
            for market in ['flexible','fixed']:
                for unit,values in [('pp',CFG['pp']),('usd',[10,-10])]:
                    inputs=[dict(start=h,unit=unit,amount=value) for h,value in zip(CFG['start'],values)]
                    s=[dict(start=k['start'],pp=k['amount'] if unit=='pp' else 0,
                            usd=k['amount']*1e6 if unit=='usd' else None) for k in inputs]
                    try:
                        q=pathset(base,B,c,p,market,s,window=w)
                        a=pathset(base,lag,c,p,market,s,'lagged',w)
                    except ValueError as exc:
                        print('Grid restriction',code,country,market,inputs,str(exc),flush=True)
                        if unit=='usd':continue
                        raise
                    bundle={}
                    for key in 'XMJ':
                        bundle[key]=[]
                        for h,t in enumerate(q[key]):
                            r=record(t,p,T+h+1);r['E']=t['E']
                            r['sensitive']=np.sign(np.round(t['E']-B[h]['E'],12))!=np.sign(np.round(a[key][h]['E']-lag[h]['E'],12))
                            bundle[key].append(r)
                    app['runs'].append(dict(code=code,focus=country,window=w,market=market,X=inputs[0],M=inputs[1],payload=encode(bundle)))
                    del q,a
        del B,lag
    js="globalThis.TradePack="+json.dumps(app,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')+";"
    out=RUN/'private';out.mkdir(exist_ok=True)
    file=out/'index.html'
    htmlbuild.write(file,htmlbuild.assemble(js))
    os.chmod(file,0o600)
    save(out/'contents.json',dict(products=list(app['products']),economies=cc,profiles=len(app['runs']),year=T))
