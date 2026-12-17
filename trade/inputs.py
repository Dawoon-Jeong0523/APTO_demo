"""Stream both BACI releases without mutating the upstream project."""
import csv,hashlib,io,json,os,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv
from core import activity,pool_add,classify,network

ROOT=Path(os.environ['EC_ROOT'])
AP=ROOT/'Projects/AI Economic Complexity'
RUN=Path(os.environ['TRADE_OUT'])
CFG=json.loads((Path(__file__).parent/'config.json').read_text())
REF='V202501'
NEW='V202601'
SOURCE=AP/'Data/processed/comparison/HS2007_HS6_20261009'
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for buf in iter(lambda:f.read(1<<20),b''):h.update(buf)
    return h.hexdigest()
def save(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.pending')
    tmp.write_text(json.dumps(obj,indent=2,default=lambda a:a.tolist() if hasattr(a,'tolist') else str(a)))
    tmp.replace(p)
def basket():
    tab=pd.read_csv(AP/'Data/reference/ai_product_catalog_hs07.csv',dtype=str,keep_default_na=False)
    ids=tab.hs2007_code.tolist()
    assert len(set(ids))==len(ids)==CFG["products"] and all(len(c)==6 and c.isdigit() for c in ids)
    return dict(zip(ids,tab.description))
def folders(v):
    return [ROOT/'Data'/s/'mat'/CFG['versions'][v]['matrix'] for s in ['export','import']]
def read_axes(v):
    a,b=[json.loads((f/'build_config.json').read_text()) for f in folders(v)]
    assert a['flow']=='export' and b['flow']=='import'
    assert a['countries']==b['countries'] and a['codes']==b['codes']
    assert all(c['baci_vintage']==v and c['value_unit']=='current thousand USD' for c in [a,b])
    ids=list(basket());cc=a['countries'];products=a['codes']
    return cc,products,np.array([products.index(p) for p in ids])
def mat(path,cc,products):
    t=pd.read_csv(path,index_col=0,keep_default_na=False)
    assert list(t.index)==cc and list(t.columns)==products
    return t.to_numpy(float)*1000
def raw(z,v,y,cc,products,ai):
    with z.open('country_codes_'+v+'.csv') as stream:
        codes={int(r['country_code']):r['country_iso2'].strip() for r in csv.DictReader(io.TextIOWrapper(stream,encoding='utf-8-sig'))}
    codes.update({490:'TW',516:'NA',711:'ZA'})
    n,k=len(cc),len(products)
    ixs=np.full(10000,-1,int);px=np.full(1000000,-1,int);ixb=np.full(k,-1,int)
    for num,s in codes.items():
        if s in cc:ixs[num]=cc.index(s)
    px[np.asarray(products,int)]=np.arange(k);ixb[ai]=np.arange(len(ai))
    x=np.zeros(n*k);m=np.zeros_like(x);f=np.zeros(len(ai)*n*n)
    rows=bad=domestic=0
    options=pacsv.ConvertOptions(column_types={'i':pa.int32(),'j':pa.int32(),'k':pa.int32(),'v':pa.float64()},include_columns=['i','j','k','v'])
    with z.open(f'BACI_HS07_Y{y}_{v}.csv') as stream:
        for batch in pacsv.open_csv(stream,read_options=pacsv.ReadOptions(block_size=1<<24,use_threads=False),convert_options=options):
            i,j,p,value=(col.to_numpy(zero_copy_only=False) for col in batch.columns)
            i=ixs[i];j=ixs[j];p=px[p]
            rows+=len(i);valid=(i>=0)&(j>=0)&(p>=0)
            bad+=int((~valid).sum());domestic+=int(((i==j)&valid).sum())
            ok=valid&(i!=j)
            i,j,p,vv=i[ok],j[ok],p[ok],value[ok]*1000.
            assert np.isfinite(vv).all() and (vv>=0).all()
            x+=np.bincount(i*k+p,vv,minlength=n*k)
            m+=np.bincount(j*k+p,vv,minlength=n*k)
            a=ixb[p];q=a>=0
            np.add.at(f,(a[q]*n+i[q])*n+j[q],vv[q])
    return x.reshape(n,k),m.reshape(n,k),f.reshape(len(ai),n,n),dict(raw_rows=rows,unmapped=bad,self_trade=domestic)
def audit(v):
    cfg=CFG['versions'][v];out=RUN/v;out.mkdir(exist_ok=True)
    cc,p,ai=read_axes(v);stats=[]
    src=ROOT/'Data/Raw Data/Product'/cfg['archive']
    digest=sha(src)
    with zipfile.ZipFile(src) as z:
        readme=z.read('Readme.txt').decode('utf8',errors='replace')
        assert cfg['released'].replace('-',' ') in readme
        for y in range(CFG['first'],cfg['T']+1):
            dest=out/f'{y}.npz';check=out/f'{y}.json'
            paths=[fd/f'mat_{y}.csv' for fd in folders(v)]
            stamp=dict(zip(['export','import'],map(sha,paths)),zip=digest)
            if dest.exists() and check.exists():
                r=json.loads(check.read_text())
                if r['sources']==stamp and sha(dest)==r['sha256']:
                    stats.append(r);continue
            x,m,f,r=raw(z,v,y,cc,p,ai)
            r.update(year=y,release=v,sources=stamp,world_usd=float(x.sum()))
            for s,b,l,q in [('export',x,f.sum(2),paths[0]),('import',m,f.sum(1),paths[1])]:
                assert np.allclose(b[:,ai].T,l,atol=.05,rtol=1e-12)
                stored=mat(q,cc,p)
                # The upstream matrix writer stores six significant digits.
                err=abs(b-stored)
                r[s+'_max_gap_usd']=float(err.max())
                r[s+'_outside_rounding']=int(np.sum(err>np.maximum(.005,b*5.0001e-6)))
                if r[s+'_outside_rounding']:raise ValueError((v,y,r))
                r[s+'_spot']={c:{p[j]:[b[cc.index(c),j],stored[cc.index(c),j]] for j in ai if p[j] in ('903141','854232')} for c in ['KR','JP']}
            assert np.allclose(x.sum(0),m.sum(0),rtol=1e-12,atol=.05)
            np.savez(dest,x=x,m=m,f=f)
            r['sha256']=sha(dest);save(check,r);stats.append(r)
            print('Audited',v,y,r['raw_rows'],flush=True)
    save(out/'inputs.json',dict(configuration=cfg,notes=readme,countries=cc,products=p,basket=basket(),sources=stats,
                                units="Nominal USD. BACI v times 1,000 once. Missing records counted as zero only on observed support. Suppression is not separately identified."))
def load(v,y):
    with np.load(RUN/v/f'{y}.npz') as data:return data['x'],data['m'],data['f']
def vintages():
    results=[]
    for y in range(2007,2024):
        a,b,_=load(REF,y);x,m,_=load(NEW,y)
        for s,u,w in [('export',a,x),('import',b,m)]:
            results.append(dict(year=y,flow=s,old_usd=u.sum(),new_usd=w.sum(),absolute_revision_usd=abs(u-w).sum(),changed=int((abs(u-w)>.005).sum())))
    pd.DataFrame(results).to_csv(RUN/'vintage.csv',index=False)
def replay(v):
    cc,pc,ai=read_axes(v);goods=list(basket());n=len(cc)
    out=RUN/v;hist=[];pool=[];report=[]
    # Exact reference replay uses archived, rounded matrices and their float32 density contract.
    for y in range(2007,CFG['versions'][v]['T']+1):
        if v==REF:x,m=[mat(q/f'mat_{y}.csv',cc,pc) for q in folders(v)]
        else:
            with np.load(out/f'{y}.npz') as r:x,m=r['x'],r['m']
        state=activity(x,m,ai)
        if v==REF:state['d']=state['d'].astype('f4')
        hist.append(state)
        pool.extend(pool_add(hist))
        state['pool_size']=len(pool)
        np.savez(out/f'activity_{y}.npz',**state)
    pool=np.array(pool);np.save(out/'pool.npy',pool)
    def cutoff(j):
        p=pool[:hist[j]['pool_size']]
        return np.quantile(p,.25) if len(p) else np.nan
    for j in range(2,len(hist)):
        y=j+2007
        q=cutoff(max(5,j) if v==REF else j)
        role=classify(hist[:j+1],ai,q,archive=v==REF)
        with np.load(out/f'{y}.npz') as z:f=z['f']
        net=network(role,f)
        np.savez(out/f'network_{y}.npz',**role,**{k:net[k] for k in ['E','G','unknown','residual']})
        if v!=REF:continue
        a=SOURCE/('part2' if y>=2012 else 'part2_extension')
        r=pd.read_parquet(a/'roles_panel.parquet',filters=[('year','=',y)])
        indices=([goods.index(str(c)) for c in r['product']],[cc.index(c) for c in r['country']])
        s=np.zeros((len(ai),n),bool);s[indices]=True
        errors={'support':int((s!=role['support']).sum())}
        for name,k in [('P_s','supply'),('S_s','need')]:
            errors[k]=int((role[k][indices]!=r[name].to_numpy()).sum())
        errors['L']=int((role['L'][indices]!=(r.role=='constraint').to_numpy()).sum())
        names=np.where(role['supply'],'supplier',np.where(role['need'],np.where(role['known'],np.where(role['L'],'constraint','choice'),'need'),'no revealed demand'))
        errors['role']=int((names[indices]!=r.role.to_numpy()).sum())
        for name,arr in [('omega',role['density']),('rca_x',role['rx']),('rca_m',role['rm']),('theta_product',np.broadcast_to(role['threshold'][:,None],s.shape))]:
            errors[name]=int((~np.isclose(r[name].to_numpy(float),arr[indices],rtol=2e-6,atol=2e-7,equal_nan=True)).sum())
        ed=pd.read_parquet(a/'edges.parquet',filters=[('year','=',y),('spec','=','main')])
        archived=np.zeros((n+1,n))
        for i,k,t in zip(ed.exporter,ed.importer,ed.E_co):
            archived[n if i=='Other' else cc.index(i),cc.index(k)]=t
        delta=abs(network(role,f,True)['E']-archived)
        errors['edges']=int((delta>1e-10).sum())
        if y>=2012:
            cell=pd.read_parquet(a/'cell_sourcing.parquet',filters=[('year','=',y)])
            ci=([goods.index(str(c)) for c in cell['product']],[cc.index(c) for c in cell.importer])
            errors['sourcing']=int((abs(f.sum(1)[ci]-cell.M.to_numpy())>.05).sum())
        report.append(dict(year=y,role_rows=len(r),positive_edges=int((archived>0).sum()),edge_max=float(delta.max()),errors=errors))
        save(out/'replication.json',report)
    if any(sum(r['errors'].values()) for r in report):raise ValueError("See replication.json. Resolve differences before release.")
