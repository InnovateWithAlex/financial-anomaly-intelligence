"""One-command validation; separate reserved evaluation after operator decision."""
import argparse, platform, zipfile
from importlib.metadata import version
from v06_engine import *
ROOT=Path(__file__).resolve().parents[1]
def versions(): return {'python':platform.python_version(),**{p:version(p) for p in ('numpy','scipy','scikit-learn','joblib','threadpoolctl')}}
def source_hashes(): return {p.name:sha(p) for p in sorted((ROOT/'scripts').glob('v06*.py'))}
def verify_manifest(run):
    m=json.loads((run/'data/manifest.json').read_text(encoding='utf-8'))
    for name,h in m['files'].items():
        if sha(run/'data'/name)!=h: raise ValueError('Data hash mismatch: '+name)
    return m
def data(run,split,truth=False): return read_csv(run/'data'/f'{split}_{"truth" if truth else "transactions"}.csv')
def prepare(run):
    history=History(); train=data(run,'train'); validation=data(run,'validation')
    x,_=transform(train,history); xv,b=transform(validation,history)
    models=fit(x); scores=score(models,xv,b)
    return history,models,validation,xv,scores
def report(rows,truth,scores): return {name:{str(k):metrics(rows,truth,v,budget=k) for k in BUDGETS} for name,v in scores.items()}
def stress(rows,truth,scores):
    lookup={t['transaction_id']:t for t in truth}; pos=[i for i,a in enumerate(rows) if int(lookup[a['transaction_id']]['label'])]; neg=[i for i,a in enumerate(rows) if not int(lookup[a['transaction_id']]['label'])]
    result={}
    for target in (.01,.06):
        r=random.Random(SEED+int(target*1000)); p=min(len(pos),round(len(neg)*target/(1-target))); n=min(len(neg),round(p*(1-target)/target)); idx=sorted(r.sample(pos,p)+r.sample(neg,n)); rr=[rows[i] for i in idx]; tt=[lookup[a['transaction_id']] for a in rr]
        result[str(target)]={'actual_prevalence':p/len(idx),'metrics':{name:metrics(rr,tt,v[idx],budget=5) for name,v in scores.items()}}
    return result
def export_rows(path,rows,truth,scores,x):
    lookup={t['transaction_id']:t for t in truth}; fields=list(FIELDS)+list(FEATURES)+list(CANDIDATES)+['evaluation_label','evaluation_family','legitimate_unusual']
    write_csv(path,[{**a,**dict(zip(FEATURES,map(float,x[i]))),**{name:float(v[i]) for name,v in scores.items()},'evaluation_label':lookup[a['transaction_id']]['label'],'evaluation_family':lookup[a['transaction_id']]['family'],'legitimate_unusual':lookup[a['transaction_id']]['legitimate_unusual']} for i,a in enumerate(rows)],fields)
def readable(title,result,selection=None):
    lines=[title,'Synthetic injected anomalies only — not confirmed errors, fraud or losses.','', 'Candidate                AP       P@5%    R@5%   flags   hit   false   missed   abs exposure EUR']
    for name,b in result.items():
        m=b['5']; lines.append(f'{name:23} {m["average_precision"]:7.3f} {m["precision"]:7.1%} {m["recall"]:7.1%} {m["flagged"]:6} {m["tp"]:5} {m["fp"]:7} {m["missed"]:8} {m["flagged_absolute_cents"]/100:18,.2f}')
    if selection: lines+=['','Highest validation average precision: '+selection, 'Not yet a frozen decision. Compare 1/3/5/10% budgets before choosing.']
    return '\n'.join(lines)+'\n'
def evidence(run,names,filename):
    files=[run/n for n in names]; hashes={p.name:sha(p) for p in files}; path=run/filename
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.name)
        z.writestr('SHA256SUMS.txt',''.join(f'{h}  {n}\n' for n,h in sorted(hashes.items())))
    return path
def validation(run):
    if run.exists(): raise ValueError('Run directory exists; preserve it or choose a new run directory')
    run.mkdir(parents=True); print('Generating and freezing chronological dataset...',flush=True)
    m=generate(run/'data'); verify_manifest(run)
    print('Computing causal features and fitting both unsupervised models...',flush=True)
    history,models,rows,x,scores=prepare(run)
    print('Evaluating validation population only...',flush=True)
    truth=data(run,'validation',True); results=report(rows,truth,scores)
    best=max(CANDIDATES,key=lambda k:(results[k]['5']['average_precision'],results[k]['5']['precision'],-CANDIDATES.index(k)))
    cutoffs={k:{str(p):float(v[ranking(rows,v)[math.ceil(len(rows)*p/100)-1]]) for p in BUDGETS} for k,v in scores.items()}
    record={'status':'VALIDATION_COMPLETE_FINAL_NOT_EVALUATED','versions':versions(),'source_hashes':source_hashes(),'dataset_manifest_sha256':sha(run/'data/manifest.json'),'split_counts':m['counts'],'training_injected_count_design':216,'validation_injected_count':sum(int(t['label']) for t in truth),'model_settings':{'scaler':'RobustScaler train only','if_estimators':150,'if_max_samples':256,'if_seed':SEED,'lof_neighbors':35,'lof_novelty':True,'contamination':'auto','features':FEATURES,'history':'prior observed transactions incl. validation; no truth'},'results':results,'validation_cutoffs':cutoffs,'recommended_by_average_precision':best,'prevalence_stress':stress(rows,truth,scores)}
    write_json(run/'validation.json',record); export_rows(run/'validation_scores.csv',rows,truth,scores,x)
    summary=readable('V06 VALIDATION — FINAL TEST NOT OPENED',results,best); (run/'VALIDATION_SUMMARY.txt').write_text(summary,encoding='utf-8'); (run/'DATA_MANIFEST.json').write_bytes((run/'data/manifest.json').read_bytes())
    p=evidence(run,['validation.json','validation_scores.csv','VALIDATION_SUMMARY.txt','DATA_MANIFEST.json'],'V06_VALIDATION_EVIDENCE_PRIVATE.zip'); print(summary); print('Private evidence:',p.name,'(inside run directory)'); print('Do not open test truth or run final evaluation yet.')
def final(run,chosen,budget):
    if (run/'FINAL_RESULT.json').exists(): raise ValueError('Final already evaluated; no retuning or repeat evaluation')
    record=json.loads((run/'validation.json').read_text(encoding='utf-8')); verify_manifest(run)
    if record['source_hashes']!=source_hashes() or record['versions']!=versions() or record['dataset_manifest_sha256']!=sha(run/'data/manifest.json'): raise ValueError('Source, data or dependency version changed after validation')
    if chosen not in CANDIDATES or budget not in BUDGETS: raise ValueError('Invalid selection')
    freeze={'chosen':chosen,'budget_percent':budget,'validation_cutoff':record['validation_cutoffs'][chosen][str(budget)],'validation_sha256':sha(run/'validation.json'),'source_hashes':source_hashes(),'versions':versions(),'dataset_manifest_sha256':record['dataset_manifest_sha256'],'comparison':'All predeclared candidates, no reselection after opening test'}
    fp=run/'FROZEN_SELECTION.json'
    if fp.exists():
        if json.loads(fp.read_text(encoding='utf-8'))!=freeze: raise ValueError('Frozen decision already exists; cannot change')
    else: write_json(fp,freeze)
    print('Selection frozen before loading final feature rows or labels.',flush=True)
    history,models,_,_,_=prepare(run); rows=data(run,'test'); x,b=transform(rows,history); scores=score(models,x,b); truth=data(run,'test',True)
    results=report(rows,truth,scores); fixed=metrics(rows,truth,scores[chosen],cutoff=freeze['validation_cutoff']); write_json(run/'FINAL_RESULT.json',{'freeze':freeze,'results':results,'selected_fixed_cutoff_result':fixed}); export_rows(run/'final_scores.csv',rows,truth,scores,x)
    summary=readable('V06 RESERVED FINAL EVALUATION — NO RETUNING',results)+f'\nFrozen choice: {chosen} at {budget}% budget\nFixed validation score cutoff: {fixed["flagged"]} final reviews, {fixed["tp"]} injected anomalies detected.\n'; (run/'FINAL_SUMMARY.txt').write_text(summary,encoding='utf-8'); print(summary); print(evidence(run,['FROZEN_SELECTION.json','FINAL_RESULT.json','FINAL_SUMMARY.txt','final_scores.csv','DATA_MANIFEST.json'],'V06_FINAL_EVIDENCE_PRIVATE.zip').name)
def main():
    p=argparse.ArgumentParser(); p.add_argument('stage',choices=['validate','final']); p.add_argument('--run',type=Path,default=ROOT/'research_run'); p.add_argument('--candidate',choices=CANDIDATES); p.add_argument('--budget',type=int,choices=BUDGETS); a=p.parse_args()
    if a.stage=='validate':validation(a.run)
    else:
        if a.candidate is None or a.budget is None:p.error('final needs explicit candidate and budget')
        final(a.run,a.candidate,a.budget)
if __name__=='__main__':main()
