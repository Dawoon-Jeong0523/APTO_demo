"""Direct expanding-window dollar models. No future realized explanatory variables."""
import numpy as np
import pandas as pd
from inputs import RUN,NEW,CFG,read_axes
from core import ratio,cagr,balance

MODELS=['carry','trend','own','cross','partner']
T=CFG['versions'][NEW]['T']
START=2007
LAST=CFG['holdout'][0]-1
def data():
    folder=RUN/NEW
    z=[]
    for y in range(START,T+1):
        with np.load(folder/f'{y}.npz') as r:z.append(r['f'])
    return np.array(z)

def designs(f,side):
    flows=f if side==0 else f.swapaxes(2,3)
    own=flows.sum(3)
    other=flows.sum(2)
    ai=read_axes(NEW)[2]
    out={}
    for t in range(3,len(own)):
        cur=own[t];world=cur.sum(1,keepdims=True)
        unit=np.maximum(1.,world/cur.shape[1]*.002)
        den=np.maximum(cur,unit)
        # Scale in original dollars. A positive denominator allows activity at zero.
        scale=np.maximum(den,own[t-2:t+1].mean(0))
        w=ratio(flows[t],cur[:,:,None])
        diversity=(flows[t]>0).sum(2)
        keep=(w*(flows[t-1]>0)).sum(2)
        market=other[t]
        mom=ratio(market-other[t-1],market+other[t-1])
        supply=np.einsum('pij,pj->pi',w,mom)
        outside=world-cur
        past=own[t-1].sum(1,keepdims=True)-own[t-1]
        with np.load(RUN/NEW/f'activity_{t+START}.npz') as r:
            rca=np.nan_to_num(r['rx' if side==0 else 'rm'])
            cap=np.nan_to_num(r['d'][:,ai].T)
            xspec=(r['rx']>1).astype(float)
            seen=r["seen"]
        trail=own[t-3:t+1]
        base=[np.ones_like(cur),cur/scale,np.log1p(cur),cur>0,(cur-own[t-1])/scale,
              ratio(cur-trail[0],cur+trail[0]),np.std(np.log1p(trail),axis=0),
              (trail>0).mean(0),np.log1p(rca)]
        prior=ratio(other[t],other[t]+den)
        cross=[prior,other[t]>0,np.log1p(other[t]),ratio(other[t]-other[t-2],other[t]+other[t-2])]
        if side:cross.extend([cap,xspec])
        partners=[(w*w).sum(2),np.log1p(diversity),keep,supply,ratio(outside-past,outside+past)]
        if not side:partners.append(cap)
        out[t]=dict(features=np.stack(base+cross+partners,axis=2),scale=scale,seen=seen,
                    cuts=[len(base),len(base+cross),len(base+cross+partners)])
    return out

def pooled(df,series,t,h):
    """Predict scaled level changes by penalized least squares and project onto nonnegative USD.
    The interaction adjustment is a product-specific slope on lagged opposite-side intensity."""
    train=list(range(3,t-h+1))
    cur=series[t];v=df[t]
    if not train:return [cur.copy() for _ in range(3)]
    features=[];responses=[]
    for k in train:
        ok=df[k]['seen']&df[k+h]['seen']
        mask=np.broadcast_to(ok,cur.shape)
        features.append(df[k]['features'][mask])
        responses.append(((series[k+h]-series[k])/df[k]['scale'])[mask])
    X=np.vstack(features);Y=np.concatenate(responses)
    # Winsorize the training response only. Keep the held-out outcomes in dollars.
    Y=np.clip(Y,-1,np.quantile(Y,.995))
    out=[]
    for i,width in enumerate(v['cuts']):
        z=X[:,:width]
        std=z.std(0);std[std<1e-8]=1.
        z=z/std
        b=np.linalg.solve(z.T@z+np.eye(width)*(len(z)*.0005),z.T@Y)/std
        pred=v['features'][:,:,:width]@b
        if i:
            # Shrink separate HS6 cross-flow slopes toward the common fit.
            num=np.zeros((len(cur),1));den=num+25.
            for k in train:
                a=df[k]['features'][:,:,:width];x=a[:,:,v['cuts'][0]]
                y=(series[k+h]-series[k])/df[k]['scale']
                keep=(df[k]['seen']&df[k+h]['seen'])[None,:]
                num+=np.sum(keep*x*(np.clip(y,-1,4)-a@b),1,keepdims=True)
                den+=np.sum(keep*x*x,1,keepdims=True)
            pred+=num/den*v['features'][:,:,v['cuts'][0]]
        out.append(np.maximum(0,cur+pred*v['scale']))
    return out

def fit(f,side):
    name=['export','import'][side]
    series=f.sum(3 if side==0 else 2)
    frames=designs(f,side)
    for t in range(8,len(series)):
        for h in range(1,6):
            if t+h>=len(series) and t!=len(series)-1:continue
            a=series[t]
            forecasts=[a,a*(1+cagr(series[:t+1]))**h]+pooled(frames,series,t,h)
            np.savez(RUN/f'{name}_{t+START}_{h}.npz',pred=np.array(forecasts),scale=frames[t]['scale'],seen=frames[t]['seen'])
def scores(rows,yhat,y,base,valid,info,bands=None):
    for tag,mask in [('all',valid),('zero',valid&(base==0)),('under_10m',valid&(base>0)&(base<1e7)),('over_10m',valid&(base>=1e7))]:
        if not mask.any():continue
        err=yhat-y;e=err[mask];n=mask.sum();total=y[mask].sum()
        data=dict(info,segment=tag,n=int(n),mae=np.abs(e).mean(),bias=e.mean(),
                  wape=abs(e).sum()/total if total else np.nan)
        for axis,k in enumerate(['country','product']):
            v=mask.sum(axis)
            data['equal_'+k+'_mae']=ratio((np.abs(err)*mask).sum(axis),v)[v>0].mean()
        if bands is not None:
            lo,hi=bands
            data.update(coverage=((lo<=y)&(y<=hi))[mask].mean(),width=(hi-lo)[mask].mean())
        rows.append(data)
def select(history,side):
    if len(history)<2:return 0
    losses=np.stack([u['loss'][side] for u in history])
    best=0
    for j in range(1,len(MODELS)):
        if losses[:,j].mean()<.98*losses[:,best].mean() and (losses[:,j]<losses[:,best]).mean()>.5:best=j
    return best
def variance(history,s,j,scale):
    if not history:return scale**2
    err=np.stack([u['relative'][s,j] for u in history])
    var=np.nanmean(err**2,axis=(0,2))[:,None]
    return np.maximum(1.,scale**2*np.maximum(.0025,np.nan_to_num(var,nan=1.)))
def reconcile(f):
    cc,products,ai=read_axes(NEW)
    actual=np.stack((f.sum(3),f.sum(2)),1)
    years=range(2015,T+1)
    rows=[];changes=[];cost=[];labels=['export','import']
    for h in range(1,6):
        print("Reconciling horizon",h,flush=True)
        history=[]
        for y in years:
            if y+h>T and y!=T:continue
            t=y-START;hold=y+h>=LAST+1
            with np.load(RUN/f'export_{y}_{h}.npz') as x,np.load(RUN/f'import_{y}_{h}.npz') as m:
                raw=np.stack([x['pred'],m['pred']]);scale=np.stack([x['scale'],m['scale']]);seen=x['seen']
            hist=[u for u in history if u['target']<=min(y,LAST)]
            idx=[select(hist,i) for i in range(2)]
            v=np.stack([variance(hist,i,j,scale[i]) for i,j in enumerate(idx)])
            choice=raw[np.arange(2),idx]
            src=np.concatenate([raw,choice[:,None]],axis=1)
            rec=np.empty_like(src)
            for j in range(len(MODELS)+1):
                for k in range(len(ai)):
                    try:
                        rec[:,j,k]=balance(*src[:,j,k],*v[:,k])
                    except (ArithmeticError,ValueError) as exc:
                        raise ArithmeticError(f"Margins failed for origin {y}, horizon {h}, model {j}, HS6 {products[ai[k]]}") from exc
            world=choice.sum(2,keepdims=True)
            prop=ratio(choice,world)*world.mean(0)
            prop=np.where(np.any(world==0,axis=0),rec[:,-1],prop)
            point=rec[:,-1]
            bounds=np.full((2,*point.shape),np.nan)
            if len(hist)>=2:
                resid=np.stack([np.abs(d['post']) for d in hist])
                q=np.nanquantile(resid,.9,axis=(0,3))[:,:,None]
                bounds=np.stack([np.maximum(point-scale*q,0),point+scale*q])
            np.savez(RUN/f'pair_{y}_{h}.npz',raw=choice,point=point,scale=scale,var=v,
                     models=np.array(MODELS)[idx],interval=bounds,proportional=prop,prior_folds=len(hist))
            for i,s in enumerate(labels):
                cost.append(dict(flow=s,origin=y,h=h,model=MODELS[idx[i]],folds=len(hist),
                                 weighted_adjustment=((point[i]-choice[i])**2/v[i]).sum(),
                                 proportional_cost=((prop[i]-choice[i])**2/v[i]).sum()))
            if y==T:continue
            z=actual[t+h]
            with np.load(RUN/NEW/f'activity_{y+h}.npz') as end:
                valid=np.broadcast_to(seen&end['seen'],z.shape[1:])
            losses=np.abs(raw-z[:,None])[:,:,valid].mean(2)
            relative=np.where(valid,(z[:,None]-raw)/scale[:,None],np.nan)
            post=np.where(valid,(z-point)/scale,np.nan)
            history.append(dict(target=y+h,loss=losses,relative=relative,post=post))
            np.save(RUN/f'error_{y}_{h}.npy',np.nan_to_num(post))
            for i,s in enumerate(labels):
                b=actual[t,i]
                info=dict(flow=s,origin=y,h=h,target=y+h,split="test" if hold else "development")
                for j,model in enumerate(MODELS+['selected']):
                    for mode,out in [('raw',src),('reconciled',rec)]:
                        scores(rows,out[i,j],z[i],b,valid,dict(info,phase=mode,model=model),
                               bounds[:,i] if mode=='reconciled' and model=='selected' and hist and np.isfinite(bounds[:,i]).all() else None)
                scores(rows,prop[i],z[i],b,valid,dict(info,phase='proportional',model='selected'))
                for event,test,guess in [
                    ('entry',(b==0)&(z[i]>0),(b==0)&(point[i]>0)),
                    ('contraction',z[i]<b,point[i]<b),
                    ('sustained_growth',np.all(np.diff(actual[t:t+h+1,i],axis=0)>0,axis=0),
                     np.all(np.diff(np.stack([b]+[np.load(RUN/f'pair_{y}_{w}.npz')['point'][i] for w in range(1,h+1)]),axis=0)>0,axis=0))]:
                    changes.append(dict(info,event=event,n=valid.sum(),actual=(valid&test).sum(),predicted=(valid&guess).sum(),tp=(valid&test&guess).sum()))
    for name,table in [('scores',rows),('events',changes),('reconciliation',cost)]:
        pd.DataFrame(table).to_csv(RUN/(name+'.csv'),index=False)
