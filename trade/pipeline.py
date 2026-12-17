"""Restart by verified stage. All heavy work is allocation-only."""
import os,sys,platform,json,datetime,traceback
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow as pa
from inputs import CFG,NEW,REF,RUN,AP,ROOT,sha,save,audit,replay,vintages,basket,read_axes
import models,networks,review,report,publish

def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def manifest():
    files=[AP/'Data/reference/ai_product_catalog_hs07.csv']
    for v,spec in CFG['versions'].items():
        cc,p,ai=read_axes(v)
        for side in ('export','import'):
            d=ROOT/'Data'/side/'mat'/spec['matrix']
            files.extend([d/'build_config.json',d/'build_summary.csv'])
            files.extend(d/f'mat_{y}.csv' for y in range(2007,spec['T']+1))
    for f in ['01_ai_enabling_trade_rca.ipynb','01a_import_trade_rca.ipynb','part2_dependence_network.ipynb',
              'figure2_dependency_network.ipynb','figure2c_edges_by_country.ipynb','sm_who_supplies_whom.ipynb',
              'README.md',*['common/'+s+'.py' for s in ('roles','data','complexity','dependency_mst','dependency_network',
              'directed_supply','flow_comparison','final_prediction_evaluation','vintage_comparison','rca_meaning')]]:
        files.append(AP/'notebooks'/f)
    for d in ['part2','part2_extension']:
        for f in ['edges','roles_panel']+(['cell_sourcing'] if d=='part2' else []):
            files.append(AP/'Data/processed/comparison/HS2007_HS6_20261009'/d/(f+'.parquet'))
    files.append(AP/'docs/08_v202601_vintage.md')
    files.extend(ROOT/'Data/Raw Data/Product'/z['archive'] for z in CFG['versions'].values())
    assert read_axes(REF)[:2]==read_axes(NEW)[:2]
    return {str(f.relative_to(ROOT)):sha(f) for f in files}

def execute():
    job=os.environ['SLURM_JOB_ID']
    smoke=os.environ['STUDY_MODE']=='smoke'
    version=os.environ['STUDY_COMMIT']
    print('Run',RUN,job,version,flush=True)
    print('V202601 • last observation 2024 • cutoff 2026-01-22 • targets 2025 through 2029',flush=True)
    data=manifest()
    output=RUN/'validation.json'
    prior=json.loads(output.read_text()) if output.exists() else {}
    checks=prior.get('stages',{}) if prior.get('commit')==version and prior.get('sources')==data else {}
    status=dict(job=job,mode='smoke' if smoke else 'full',source_revision=version,commit=version,started=now(),
        config=CFG,command=sys.argv,python=sys.version,platform=platform.platform(),numpy=np.__version__,pandas=pd.__version__,
        pyarrow=pa.__version__,sources=data,stages=checks,completed=False)
    save(output,status)
    def stage(label,fn):
        nonlocal checks
        if checks.get(label,{}).get('passed'):
            print("Reusing",label,flush=True);return
        print('Running',label,flush=True)
        z=dict(started=now(),job=job,passed=False);checks[label]=z;save(output,status)
        try:fn()
        except Exception:
            z.update(failure=traceback.format_exc(),ended=now())
            save(output,status)
            with open(RUN/'failures.log','a') as fp:fp.write(z['failure']+'\n')
            raise
        z.update(passed=True,ended=now());save(output,status)
    for v in [REF,NEW]:
        stage(v+'_audit',lambda:audit(v))
        stage(v+'_history',lambda:replay(v))
    stage('overlap',vintages);stage('v2',review.reference)
    F=models.data()
    for i,name in enumerate(['export','import']):stage(name,lambda:models.fit(F,i))
    stage('margins',lambda:models.reconcile(F))
    stage('backtest',lambda:networks.evaluation(F))
    stage('calibration',lambda:networks.calibration(F))
    stage('scenario',lambda:networks.scenarios(F,smoke))
    stage('uncertainty',lambda:networks.draws(F,smoke))
    stage('case_review',lambda:review.reviews(smoke))
    stage('report',lambda:report.report(smoke))
    stage('offline',lambda:publish.build(F,smoke))
    status.update(completed=True,finished=now(),outputs={str(p.relative_to(RUN)):dict(size=p.stat().st_size,sha256=sha(p))
        for p in RUN.rglob('*') if p.is_file() and p!=output and 'browser' not in p.parts})
    save(output,status)
if __name__=='__main__':execute()
