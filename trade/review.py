"""Read-only case review. Run under the same allocation and TRADE_OUT as the pipeline."""
import os,csv,json
from pathlib import Path
import numpy as np
import pandas as pd
from inputs import RUN,CFG,NEW,REF,basket,read_axes,load,mat,folders,SOURCE,save
def reference():
    cc,pc,ai=read_axes(REF)
    selected=[cc.index(c) for c in ['KR','US','JP','CN','DE']]
    kr=cc.index('KR');p=pc.index('903141')
    x=mat(folders(REF)[0]/'mat_2023.csv',cc,pc)
    a=mat(folders(REF)[0]/'mat_2018.csv',cc,pc)
    y0=x[selected,p]
    g=np.clip(((y0/a[selected,p])**.2-1)/2,-.1,.1)
    with np.load(RUN/REF/'network_2023.npz') as r:
        locked=r['L'][:,kr]
        assert locked.sum()==13 and locked[list(basket()).index('903141')]
    ref=pd.read_parquet(SOURCE/'part2/roles_panel.parquet',filters=[('year','=',2023),('country','=','KR')])
    assert (ref.role=='constraint').sum()==13 and ref.loc[ref['product'].astype(str)=='903141','role'].iat[0]=='constraint'
    rows=[]
    expected=[[196.76,.8753,0,13],[208.33,.9254,0,13],[226.53,1.0039,1,13],[252.39,1.1148,2,12]]
    for pp,goal in zip([0,2,5,9],expected):
        z=y0.copy();above=0
        for year in range(2024,2029):
            rate=g.copy()
            if year>=2026:rate[0]+=pp/100
            z*=1+rate
            delta=(z-y0).sum()
            rca=z[0]/(x[kr].sum()+z[0]-y0[0])*(x.sum()+delta)/(x[:,p].sum()+delta)
            above+=int(year>=2026 and rca>1)
            rows.append(dict(year=year,pp=pp,usd=z[0],rca=rca,above=above,conditional_G=13-int(above>=2)))
        assert [round(z[0]/1e6,2),round(rca,4),above,13-int(above>=2)]==goal
    pd.DataFrame(rows).to_csv(RUN/'v2.csv',index=False)
    return rows
def reviews(smoke=False):
    cases=CFG['cases'][:1 if smoke else 2]
    products=list(basket());cc,_,ai=read_axes(NEW);n=len(cc);top=[];paths=[];quant=[];events=[]
    sample=json.loads((RUN/'draws.json').read_text())['sampled']
    for country,code in cases:
        c=cc.index(country);p=products.index(code)
        for market in ['flexible','fixed']:
            folder=RUN/f'{country}_{code}'/market
            table=pd.read_parquet(folder/'margins.parquet')
            assert table['product'].nunique()==103 and len(table)==n*103*5*2
            for h in range(1,6):
                with np.load(folder/f'B{h}.npz') as a,np.load(folder/f'J{h}.npz') as b:
                    assert np.allclose(b['E']-a['E'],b['delta'],atol=1e-12)
                    assert np.allclose(b['focus']+b['other'],b['role']+b['mix'],atol=1e-12)
                    i=np.argmax(abs(b['delta'][:,c]))
                    top.append(dict(country=country,product=code,h=h,market=market,largest_supplier=cc[i],
                        edge_change=b['delta'][i,c],status=b['role'][i,c],mix=b['mix'][i,c],
                        focal=b['focus'][i,c],other=b['other'][i,c],sensitive=b['allocation_sensitive'][i,c]))
                    for flow,k in [('export',0),('import',1)]:
                        row=table[(table.flow==flow)&(table.h==h)&(table.country==country)&(table['product']==code)].iloc[0]
                        assert abs(row.baseline-a['point'][k,p,c])<.05 and abs(row.alternative-b['point'][k,p,c])<.05
                for side in 'BXMJ':
                    vals=[]
                    for origin in sorted(set(sample)):
                        with np.load(folder/'blocks'/f'{origin}_{side}.npz') as q:
                            vals.extend([[*q['point'][h-1,:,p,c],q['E'][h-1,i,c],q['G'][h-1,c],int(q['L'][h-1,p,c])]]*sample.count(origin))
                    v=np.asarray(vals)
                    if side=='B':u=v.copy()
                    for j,key in enumerate(['exports','imports','edge','G','L']):
                        qlo,qhi=np.quantile(v[:,j],[.05,.95])
                        dlo,dhi=np.quantile(v[:,j]-u[:,j],[.05,.95])
                        quant.append(dict(country=country,code=code,h=h,market=market,scenario=side,measure=key,supplier=cc[i],
                            low=qlo,high=qhi,delta_low=dlo,delta_high=dhi,blocks=len(set(sample)),calibrated=False))
        for v in (REF,NEW):
            for year in range(2007,CFG['versions'][v]['T']+1):
                x,m,f=load(v,year)
                with open(folders(v)[1]/f'mat_{year}.csv') as fp:
                    rows=csv.reader(fp);ix=next(rows).index(code)
                    archived=next(float(r[ix])*1000 for r in rows if r[0]==country)
                raw=f[p,:,c];amt=m[c,ai[p]]
                leaders=np.argsort(-raw)[:5]
                paths.append(dict(release=v,country=country,code=code,year=year,export_usd=x[c,ai[p]],import_usd=amt,
                    bilateral_usd=sum(raw),archived_usd=archived,import_RCA=amt/m[c].sum()*m.sum()/m[:,ai[p]].sum() if amt and m[c].sum() else 0,
                    leaders=json.dumps([[cc[j],raw[j]/amt] for j in leaders if raw[j]>0])))
    for year in range(2013,2024):
        with np.load(RUN/REF/f'network_{year-1}.npz') as b,np.load(RUN/REF/f'network_{year}.npz') as a:
            good,ctry=np.where(a['known']&b['known']&(a['need']!=b['need'])&(a['L']!=b['L']))
            for k,j in zip(good,ctry):
                if cc[j]!='KR':continue
                events.append(dict(year=year,country=cc[j],code=products[k],old_need=bool(b['need'][k,j]),need=bool(a['need'][k,j]),
                    old_L=bool(b['L'][k,j]),new_L=bool(a['L'][k,j]),change=(int(a['L'][k,j])-int(b['L'][k,j]))/103))
    if not events:raise ValueError("No observed need transition with a lock-in change")
    for name,rows in [('case_history',paths),('largest_incoming',top),('observed_need',events),('block_ranges',quant)]:
        pd.DataFrame(rows).to_csv(RUN/f'{name}.csv',index=False)
    print(pd.DataFrame(top).to_string(index=False))
    print(pd.DataFrame(paths).query('year == 2024').to_string(index=False))
if __name__=='__main__':
    reference();reviews(os.environ.get('STUDY_MODE')=='smoke')
