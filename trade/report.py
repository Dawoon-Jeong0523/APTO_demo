"""Render the private case summaries from the saved primary-keyed tables."""
from pathlib import Path
import numpy as np
import pandas as pd
from inputs import RUN,CFG,NEW,save
from models import T
def spark(a,b,unit):
    vals=np.r_[a,b];lo=min(vals);span=max(max(vals)-lo,1e-12)
    data=[]
    for y,col in zip([a,b],['#125575','#ae4263']):
        pts=' '.join(f'{50+110*i},{135-102*(v-lo)/span:.3f}' for i,v in enumerate(y))
        data.append(f'<polyline fill="none" stroke="{col}" stroke-width="3" points="{pts}"/>')
    return '<svg viewBox="0 0 560 175"><text x="15" y="16">'+unit+'</text>'+''.join(data)+''.join(f'<text x="{30+110*i}" y="164">{T+i+1}</text>' for i in range(5))+'</svg>'
def report(smoke):
    s=pd.read_csv(RUN/'scores.csv')
    e=pd.read_csv(RUN/'network_scores.csv')
    c=pd.read_csv(RUN/'block_ranges.csv',dtype={'code':str})
    held=s[(s.split=='test')&(s.segment=='all')&s.h.isin([1,3,5])]
    net=e[e.split=='test']
    h=['<!doctype html><html lang="en"><meta charset="utf-8"><title>APTO research review</title><style>body{max-width:1080px;margin:30px auto;padding:18px;font:16px/1.5 system-ui;color:#153345}div{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}td,th{padding:6px;border:1px solid #dce5e5}th{background:#e1f0ef}svg{width:45%;min-width:330px}</style><main><h1>APTO · Trade and dependency review</h1>']
    h.append('<p>HS 2007, BACI V202601. Data end in 2024. The release was available on 22 January 2026. The 2025 path is a nowcast at release. Subsequent paths through 2029 use no later inputs. Values are nominal dollars. All backtests use revised history with the same two-calendar-year vintage delay. The first target year precedes availability.</p>')
    comparison=[]
    for side,data,metric,selected in [('Exports',held[held.flow=='export'],'mae','selected'),
                                       ('Imports',held[held.flow=='import'],'mae','selected'),
                                       ('Directed edges',net,'full_mae','adaptive')]:
        if side!='Directed edges':data=data[data.phase=='reconciled']
        for horizon in (1,3,5):
            r=data[data.h==horizon].pivot(index='target',columns='model',values=metric)[['carry',selected]].dropna()
            comparison.append(dict(target=side,metric=metric,h=horizon,folds=len(r),persistence=r['carry'].mean(),
                forecast=r[selected].mean(),improvement=r['carry'].mean()-r[selected].mean(),
                persistence_wins=int((r['carry']<r[selected]).sum())))
    h.append('<h2>Comparison with persistence</h2><p>Each test year has equal weight. The trade errors are in current dollars and the edge errors are dimensionless. A positive improvement indicates a lower mean absolute error.</p><div>'+pd.DataFrame(comparison).to_html(index=False)+'</div>')
    h.append('<p>Coverage uses the empirical range of paired residual paths completed at the evaluation origin. Five-year coverage is unavailable when no qualified five-year error block has matured. Repeated sampling of a few historical paths cannot validate an event probability.</p>')
    for code,product in CFG['cases'][:1 if smoke else 2]:
        for market in ('flexible','fixed'):
            path=RUN/f'{code}_{product}'/market
            t=pd.read_csv(path/'outlook.csv')
            b=t[t.scenario=='B'];j=t[t.scenario=='J']
            h.append(f'<h2>{code} · {product} · {market} world</h2><p>Blue shows B. Rose shows J. The first year of adjustment is 2026 with +5 percentage points on export growth and +3 on import growth. Conditional assumptions have no causal interpretation.</p>')
            for key,unit in [('export','Exports in USD'),('imports','Imports in USD'),('incoming','Incoming exposure'),('outgoing','Outgoing exposure')]:
                h.append(spark(b[key].to_numpy(),j[key].to_numpy(),unit))
            h.append('<div>'+t[['year','scenario','export','imports','rx','rm','G','incoming','outgoing','unknown']].to_html(index=False)+'</div>')
            q=c[(c.country==code)&(c.code==product)&(c.market==market)&(c.scenario=='J')]
            h.append('<h3>Paired error-block sensitivities</h3><p>Exploratory 5th and 95th percentiles. Few independent historical blocks are available. No transition probabilities are calibrated.</p><div>'+q.to_html(index=False)+'</div>')
    for title,df in [('Held-out trade outcomes',held),('Held-out supplier networks',net),
                     ('Coverage of earlier paired error blocks',pd.read_csv(RUN/'calibration.csv')),
                     ('Lock-in transition counts and accuracy',pd.read_csv(RUN/'transitions.csv').query("split == 'test'")),('Largest incoming changes',pd.read_csv(RUN/'largest_incoming.csv')),('Observed role transitions',pd.read_csv(RUN/'observed_need.csv')),('Conditional 2023-origin export replay',pd.read_csv(RUN/'v2.csv'))]:
        h.append('<h2>'+title+'</h2><div>'+df.to_html(index=False)+'</div>')
    h.append('<p>Coverage and interval widths are empirical diagnostics. Full-support error includes zero edges. Union error uses edges with any positive observed or predicted weight. The two diagnostic oracles deliberately use realized values and never enter selection.</p></main></html>')
    (RUN/'report.html').write_text(''.join(h))
    stat=dict(release=NEW,origin=T,holdout=CFG['holdout'],window='revised histories',forecast_years=list(range(T+1,T+6)),test_rows=len(held),network_rows=len(net),independent_blocks=3)
    save(RUN/'summary.json',stat)
