"""Rolling networks, paired scenarios and forecast diagnostics."""
import json
import numpy as np
import pandas as pd
from inputs import CFG,RUN,NEW,read_axes,basket,load,save
from models import T
from core import activity,pool_add,classify,network,decompose,balance,target,flow,sourcing,ratio

def saved(p):
    with np.load(p) as a:return dict(a)
def observed(y,f):
    role=saved(RUN/NEW/f'network_{y}.npz')
    return dict(role,**dict(shares=ratio(f,f.sum(1)[:,None,:])))
def basis(y,F):
    cc,k,ai=read_axes(NEW)
    hist=[saved(RUN/NEW/f'activity_{i}.npz') for i in range(y-5,y+1)]
    x,m,_=load(NEW,y)
    return dict(cc=cc,ai=ai,x=x,m=m,history=hist,
                pool=np.load(RUN/NEW/'pool.npy')[:int(hist[-1]['pool_size'])],
                observed=observed(y,F[y-2007]),origin=y,
                pair=[saved(RUN/f'pair_{y}_{h}.npz') for h in range(1,min(5,T-y if y<T else 5)+1)],
                last=F[y-2007],recent=F[max(0,y-2014):y-2006])
def advance(base,hist,pool,point,f,step):
    ai=base['ai']
    x=base['x'].copy();m=base['m'].copy()
    x[:,ai],m[:,ai]=point[0].T,point[1].T
    a=activity(x,m,ai,full=step<=2)
    hist.append(a)
    pool.append(pool_add(hist))
    values=np.concatenate(pool)
    common=np.quantile(values,.25) if len(values) else np.nan
    r=classify(hist,ai,common)
    return dict(r,**network(r,f),point=point,flow=f,common=common,
                total=np.stack([x.sum(1),m.sum(1)]))
def baseline(base,mode='adaptive',error=None,real=None,window=5):
    hist=base['history'].copy();pool=[base['pool']]
    prior=sourcing(base['recent'],mode,window)
    rows=[]
    for h,z in enumerate(base['pair']):
        point=z['point'].copy()
        if error is not None:
            raw=np.maximum(0,point+error[h]*z['scale'])
            for p in range(point.shape[1]):point[:,p]=balance(*raw[:,p],*z['var'][:,p])
        if real is not None:point=np.stack([real[h].sum(2),real[h].sum(1)])
        f=flow(*point,prior)
        rows.append(advance(base,hist,pool,point,f,h+1))
    return rows
def predict(base,B,c,p,channel,market,shocks,mode='adaptive',window=5):
    if channel=='B':return B
    hist=base['history'].copy();pool=[base['pool']]
    prior=sourcing([z[p:p+1] for z in base["recent"]],mode,window)[0]
    # Sourcing expects a product axis.
    prev=np.array([base['x'][c,base['ai'][p]],base['m'][c,base['ai'][p]]])
    ref=prev.copy();out=[]
    for h,b in enumerate(B,1):
        now=b['point'][:,p,c]
        pin=[target(prev[j],now[j],ref[j],h,**shocks[j]) if channel in (key,'J') else now[j]
             for j,key in enumerate(('X','M'))]
        z=b['point'].copy();f=b['flow'].copy()
        if not np.array_equal(now,pin):
            w=z[0,p].sum() if market=='fixed' else None
            z[:,p]=balance(*z[:,p],*base['pair'][h-1]['var'][:,p],pin=(c,*pin),fixed=w)
            f[p]=flow(z[0,p:p+1],z[1,p:p+1],prior[None])[0]
        if not np.allclose(z[:,p,c],pin,atol=.005,rtol=1e-13):raise AssertionError("Target was relaxed")
        out.append(advance(base,hist,pool,z,f,h))
        prev=np.array(pin);ref=now
    return out
def pathset(base,B,c,p,market,shocks,mode='adaptive',window=5):
    return {k:predict(base,B,c,p,k,market,shocks,mode,window) for k in "BXMJ"}

def evaluation(F):
    rows=[];events=[]
    for y in range(2015,T):
        b=basis(y,F)
        actual=F[y-2006:y-2006+len(b['pair'])]
        prev=b['observed']
        estimate=baseline(b);lag=baseline(b,'lagged')
        oracle=baseline(b,real=actual)
        for h in [1,3,5]:
            if y+h>T:continue
            i=h-1;real=observed(y+h,actual[i])
            fixed=dict(estimate[i],**network(estimate[i],b['last']))
            diag=dict(estimate[i],**network(estimate[i],actual[i]))
            for label,pred in [('carry',prev),('fixed_share',fixed),('lagged_fit',lag[i]),
                               ('adaptive',estimate[i]),('diagnostic_true_shares',diag),
                               ('diagnostic_true_margins',oracle[i])]:
                mask=pred['known']&real['known']&prev['known']
                # Common role support. Include all non-domestic suppliers.
                e=[];counts=[]
                for a in [pred,real]:
                    L=a['L']&mask
                    e.append(np.einsum('pij,pj->ij',a['shares'],L)/len(L))
                    counts.append(L.sum(0))
                delta=abs(e[0]-e[1]);dest=mask.any(0)
                domain=np.broadcast_to(dest,delta.shape)&~np.eye(len(dest),dtype=bool)
                union=domain&((e[1]>0)|(e[0]>0))
                same=(e[1].sum(0)>0)&dest
                top=(e[1].argmax(0)==e[0].argmax(0))&(e[0].sum(0)>0)
                def mean(x,k):return float(x[k].mean()) if k.any() else np.nan
                true_f=actual[i]
                sim=b['last'] if label in ('carry','fixed_share') else actual[i] if label=='diagnostic_true_shares' else pred['flow']
                a_s=true_f.sum(1)>0;a_d=true_f.sum(2)>0
                t=ratio(true_f,true_f.sum(2)[:,:,None]);u=ratio(sim,sim.sum(2)[:,:,None])
                meta=dict(origin=y,h=h,target=y+h,model=label,split='test' if y+h in CFG['holdout'] else 'development')
                rows.append(dict(meta,n_union=union.sum(),n_full=domain.sum(),positive_real=(e[1]>0).sum(),
                                 supplier_tv=mean(np.abs(real['shares']-pred['shares']).sum(1)/2,a_s),
                                 destination_tv=mean(np.abs(t-u).sum(2)/2,a_d),
                                 full_mae=mean(delta,domain),union_mae=mean(delta,union),
                                 g_mae=mean(abs(counts[0]-counts[1]),dest),n_g=dest.sum(),
                                 top_recovery=mean(top,same),top_n=same.sum()))
                for sign in [0,1]:
                    at=mask&(prev['L']!=sign)
                    truth=at&(real['L']==sign);guess=at&(pred['L']==sign)
                    hit=(truth&guess).sum()
                    events.append(dict(meta,transition='enter' if sign else 'leave',at_risk=at.sum(),positive=truth.sum(),
                                       predicted=guess.sum(),tp=hit,precision=hit/guess.sum() if guess.any() else np.nan,
                                       recall=hit/truth.sum() if truth.any() else np.nan))
        print('Network origin',y,flush=True)
    pd.DataFrame(rows).to_csv(RUN/'network_scores.csv',index=False)
    pd.DataFrame(events).to_csv(RUN/'transitions.csv',index=False)
def write_case(folder,base,paths,c,p,market,alt):
    folder.mkdir(parents=True,exist_ok=True)
    cc=np.array(base['cc']);goods=np.array(list(basket()));n=len(cc)
    times=[];changes=[];details=[]
    for h in range(1,6):
        pair=base['pair'][h-1]
        b=paths['B'][h-1];x=paths['X'][h-1];m=paths['M'][h-1];j=paths['J'][h-1]
        # Full matrices retain zero links. Slices for unchanged products point back to B.
        for channel,seq in paths.items():
            t=seq[h-1]
            g=t['G'];e=t['E'];scenario=channel
            same=b if channel!='B' else base['observed']
            diff=decompose(same,t,p)
            u=alt[channel][h-1];av=alt['B'][h-1] if channel!='B' else base['observed']
            sensitive=np.sign(np.round(diff['delta'],12))!=np.sign(np.round(u['E']-av['E'],12))
            changes.append(dict(market=market,scenario=channel,h=h,year=T+h,export=t['point'][0,p,c],
                                imports=t['point'][1,p,c],world=t['point'][0,p].sum(),G=g[c],
                                unknown=t['unknown'][c],rx=t['rx'][p,c],rm=t['rm'][p,c],
                                incoming=e[:,c].sum(),outgoing=e[c].sum(),density=t['density'][p,c],
                                need=bool(t['need'][p,c]),supply=bool(t['supply'][p,c]),L=bool(t['L'][p,c]),
                                threshold=t['threshold'][p],compared_with='B' if channel!='B' else 'observed'))
            if channel=='B':
                f=t['flow']
                np.savez_compressed(folder/f'B{h}_bilateral.npz',flow=f,shares=t['shares'],contribution=t['shares']*t['L'][:,None,:]/len(goods))
            np.savez_compressed(folder/f'{channel}{h}.npz',**{key:t[key] for key in t if key not in ('flow','shares')},
                flow_focal=t['flow'][p],share_focal=t['shares'][p],**diff,allocation_sensitive=sensitive,
                G_change=t['G']-same['G'],coverage_change=t['known']!=same['known'],partner_edge=u['E'])
            details.append(dict(h=h,scenario=channel,row_residual=float(abs(t['flow'].sum(2)-t['point'][0]).max()),
                                column_residual=float(abs(t['flow'].sum(1)-t['point'][1]).max()),
                                sensitive_edges=int(sensitive.sum())))
        np.savez_compressed(folder/f'interaction_{h}.npz',**{a:j[a]-x[a]-m[a]+b[a] for a in ['G','E','point']})
        idx=np.indices(j['L'].shape)
        for side,s in enumerate(['export','import']):
            times.append(pd.DataFrame(dict(release=NEW,origin=T,year=T+h,h=h,flow=s,model=pair['models'][side],
                     market=market,scenario='J',product=goods[idx[0].ravel()],country=cc[idx[1].ravel()],
                     observed_T=(base['x'] if side==0 else base['m'])[:,base['ai']].T.ravel(),
                     raw=pair['raw'][side].ravel(),baseline=b['point'][side].ravel(),
                     alternative=j['point'][side].ravel(),delta=(j['point'][side]-b['point'][side]).ravel(),
                     baseline_rca=b[['rx','rm'][side]].ravel(),rca=j[['rx','rm'][side]].ravel(),
                     baseline_eligible=b['support'].ravel(),eligible=j['support'].ravel(),
                     low=pair['interval'][0,side].ravel(),high=pair['interval'][1,side].ravel())))
    pd.concat(times,ignore_index=True).to_parquet(folder/'margins.parquet',index=False)
    pd.DataFrame(changes).to_csv(folder/'outlook.csv',index=False)
    save(folder/'checks.json',details)

def scenarios(F,smoke):
    base=basis(T,F)
    B=baseline(base)
    A=baseline(base,'lagged')
    for country,good in CFG['cases'][:1 if smoke else 2]:
        c=base['cc'].index(country);p=list(basket()).index(good)
        shocks=[dict(start=h,pp=r) for h,r in zip(CFG['start'],CFG['pp'])]
        for market in ['flexible','fixed']:
            folder=RUN/f'{country}_{good}'/market
            paths=pathset(base,B,c,p,market,shocks)
            alt=pathset(base,A,c,p,market,shocks,'lagged')
            write_case(folder,base,paths,c,p,market,alt)
            for key in 'BXMJ':
                for year,point in enumerate(predict(base,B,c,p,key,market,[dict(start=1,pp=0)]*2)):
                    assert np.array_equal(point['point'],B[year]['point'])
                    assert np.max(np.abs(point['E']-B[year]['E']))<1e-12
            del paths,alt
        print('Case complete',country,good,flush=True)

def draws(F,smoke):
    """Block-resample all products, economies, flows and horizons together. Reuse exact duplicate blocks."""
    base=basis(T,F)
    rng=np.random.default_rng(CFG['seed'])
    origins=[o for o in range(2015,CFG['holdout'][0]-5) if all((RUN/f'error_{o}_{h}.npy').exists() for h in range(1,6))]
    if not origins:raise ValueError("No completed pre-holdout error blocks")
    sampled=rng.choice(origins,2 if smoke else CFG['draws'],replace=True)
    save(RUN/'draws.json',dict(sampled=sampled,independent_origins=origins,probabilities_released=False))
    for o in sorted(set(sampled)):
        errors=[np.load(RUN/f'error_{o}_{h}.npy') for h in range(1,6)]
        B=baseline(base,error=errors)
        for country,good in CFG['cases'][:1 if smoke else 2]:
            c=base['cc'].index(country);p=list(basket()).index(good)
            shocks=[dict(start=h,pp=r) for h,r in zip(CFG['start'],CFG['pp'])]
            for market in ['flexible','fixed']:
                dest=RUN/f'{country}_{good}'/market/'blocks';dest.mkdir(exist_ok=True)
                paths=pathset(base,B,c,p,market,shocks)
                for k,seq in paths.items():
                    np.savez_compressed(dest/f'{o}_{k}.npz',**{name:np.stack([z[name] for z in seq]) for name in ['point','E','G','L','known']})
                del paths
        del B

def calibration(F):
    """Coverage on held-out outcomes using only joint error paths completed by each origin."""
    rows=[]
    for year in CFG['holdout']:
        for h in (1,3,5):
            y=year-h
            years=[j for j in range(2015,min(y,min(CFG['holdout'])-1)-h+1)
                   if all((RUN/f'error_{j}_{i}.npy').is_file() for i in range(1,h+1))]
            info=dict(origin=y,h=h,target=year,blocks=len(years),nominal=.9,calibrated=False)
            if len(years)<2:
                rows.append(dict(info,measure='unavailable',reason='Fewer than two completed error blocks'))
                continue
            b=basis(y,F)
            b['pair']=b['pair'][:h]
            obs=F[year-2007];real=observed(year,obs)
            real['point']=np.stack([obs.sum(2),obs.sum(1)])
            # Keep the complete joint error history within each draw, including all markets.
            draws=[]
            for o in years:
                err=[np.load(RUN/f'error_{o}_{j}.npy') for j in range(1,h+1)]
                t=baseline(b,error=err)[-1]
                draws.append({k:t[k] for k in ('point','known','E','G','L')})
                del t
            known=real['known']&b['observed']['known']&np.logical_and.reduce([d['known'] for d in draws])
            # Comparisons of full-basket exposure require complete importer support.
            ok=known.all(0)
            domain=np.broadcast_to(ok,real['E'].shape)&~np.eye(len(ok),dtype=bool)
            with np.load(RUN/NEW/f'activity_{year}.npz') as end:
                seen=b['history'][-1]['seen']&end['seen']
            valid=np.broadcast_to(seen,known.shape)
            for label,key,idx,mask in [('X','point',0,valid),('M','point',1,valid),('G','G',None,ok),
                                       ('E','E',None,domain),('L','L',None,known)]:
                def values(record):
                    z=record[key] if idx is None else record[key][idx]
                    return z[mask].astype(float)
                a=values(real)
                if not len(a):
                    rows.append(dict(info,measure=label,n=0,reason='No common support'))
                    continue
                low,high=np.quantile(np.stack([values(d) for d in draws]),[.05,.95],axis=0)
                inside=(low<=a)&(a<=high)
                rows.append(dict(info,measure=label,n=len(a),coverage=inside.mean(),width=(high-low).mean()))
                if key=='L':
                    changed=a!=values(b['observed'])
                    rows.append(dict(info,measure='L_transition',n=int(changed.sum()),
                        coverage=inside[changed].mean() if changed.any() else np.nan,
                        width=(high-low)[changed].mean() if changed.any() else np.nan))
            print('Coverage review',y,h,len(years),flush=True)
    pd.DataFrame(rows).to_csv(RUN/'calibration.csv',index=False)
