"""Synthetic financial anomaly experiments. Truth is never an input to features/fitting."""
from collections import defaultdict, Counter, deque
from datetime import date, timedelta
from pathlib import Path
import csv, hashlib, math, random, statistics, json
import numpy as np
from sklearn.preprocessing import RobustScaler
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.metrics import average_precision_score
from threadpoolctl import threadpool_limits

SEED=60401
SPLITS={'train':(7200,0,212),'validation':(2400,212,273),'test':(2400,273,365)}
FAMILIES=('amount','timing','context','duplicate','frequency','multivariate')
CATS=('Office','Freight','Equipment','Maintenance','Utilities','Insurance','IT','Professional')
CENTRES=('Operations','Administration','Engineering','Logistics')
FIELDS=('transaction_id','posting_date','supplier','category','cost_centre','invoice_reference','amount_cents','posting_delay_days')
FEATURES=('log_absolute_amount','credit','weekend','month_end','posting_delay','log_prior_supplier_count','new_supplier','log_amount_ratio','robust_amount_deviation','category_surprise','centre_surprise','recent_frequency_ratio','duplicate_reference')
BUDGETS=(1,3,5,10)
CANDIDATES=('rules','robust','materiality','isolation_forest','lof','rules_plus_if')

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write_csv(path, rows, fields):
    with Path(path).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n'); w.writeheader(); w.writerows(rows)
def read_csv(path):
    with Path(path).open(encoding='utf-8',newline='') as f: return list(csv.DictReader(f))
def write_json(path,x): Path(path).write_text(json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')

def generate(root,seed=SEED):
    """Fixed chronological allocations; deterministic random injection; no truth-coded IDs."""
    root=Path(root); root.mkdir(parents=True,exist_ok=False)
    r=random.Random(seed); epoch=date(2025,1,1)
    suppliers=[]
    for i in range(120):
        c=CATS[i%len(CATS)]; base=int(100*math.exp(r.uniform(math.log(80),math.log(22000))))
        suppliers.append((f'S{r.getrandbits(48):012x}',c,CENTRES[i%4],base,r.uniform(.22,.72),r.uniform(.35,2.0)))
    counts={}; all_ids=set(); all_refs=set()
    def token(prefix,used):
        while True:
            x=f'{prefix}{r.getrandbits(64):016x}'
            if x not in used: used.add(x); return x
    def normal(s,d,legit=False):
        sid,cat,cc,base,sigma,_=s
        seasonal=1.35 if (cat in ('Equipment','Maintenance') and d.month in (3,6,9,12)) else 1.0
        amount=max(100,round(base*seasonal*math.exp(r.gauss(0,sigma))))
        if r.random()<.055: amount=-max(100,round(amount*r.uniform(.12,.95)))
        if legit: amount=round(amount*r.uniform(2.5,6.0))
        return dict(transaction_id=token('T',all_ids),posting_date=d.isoformat(),supplier=sid,category=cat if r.random()<.93 else r.choice(CATS),cost_centre=cc if r.random()<.90 else r.choice(CENTRES),invoice_reference=token('I',all_refs),amount_cents=amount,posting_delay_days=max(0,round(r.gauss(5,3)))+(r.randrange(7,21) if legit and r.random()<.35 else 0))
    for split,(n,start,end) in SPLITS.items():
        active=suppliers[:108 if split=='train' else 114 if split=='validation' else 120]
        # Periodic suppliers and seasonal effects, some late arrivals and legitimate bursts.
        rows=[]; truth={}
        for i in range(n):
            d=epoch+timedelta(days=r.randrange(start,end))
            weights=[s[5]*(.20 if s[1]=='Insurance' and d.day not in (1,2,3,28,29,30,31) else 1) for s in active]
            s=r.choices(active,weights=weights,k=1)[0]
            if d.weekday()>=5 and r.random()<.82:
                d=max(epoch+timedelta(days=start),d-timedelta(days=d.weekday()-4))
            legit=r.random()<.035
            a=normal(s,d,legit); rows.append(a); truth[a['transaction_id']]={'transaction_id':a['transaction_id'],'label':0,'family':'normal','legitimate_unusual':int(legit)}
        rows.sort(key=lambda x:(x['posting_date'],x['transaction_id']))
        # Choose by random row positions, not by amount or rule result. Labels never enter rows.
        eligible=[i for i in range(1,n) if not truth[rows[i]['transaction_id']]['legitimate_unusual']]
        chosen=r.sample(eligible,n*3//100); family_list=list(FAMILIES)*(len(chosen)//len(FAMILIES)); r.shuffle(family_list)
        assigned=dict(zip(chosen,family_list)); clean=[i for i in range(n) if i not in assigned]
        lookup={s[0]:s for s in active}
        for i,f in sorted(assigned.items()):
            a=rows[i]; t=truth[a['transaction_id']]; t.update(label=1,family=f)
            if f=='amount': a['amount_cents']=round(a['amount_cents']*r.choice([r.uniform(2,4),r.uniform(5,12),r.uniform(.04,.20)])) or 1
            elif f=='timing':
                if r.random()<.6: a['posting_delay_days']+=r.randrange(10,55)
                else:
                    d=date.fromisoformat(a['posting_date']); d+=timedelta(days=(5-d.weekday())%7); a['posting_date']=min(d,epoch+timedelta(days=end-1)).isoformat()
            elif f=='context':
                if r.random()<.7: a['category']=r.choice([x for x in CATS if x!=a['category']])
                else: a['cost_centre']=r.choice([x for x in CENTRES if x!=a['cost_centre']])
            elif f=='duplicate':
                earlier=[j for j in clean if j<i and rows[j]['posting_date']<a['posting_date']]
                if not earlier: earlier=[j for j in clean if j<i]
                if earlier:
                    p=rows[r.choice(earlier[-min(100,len(earlier)):])]
                    for key in ('supplier','category','cost_centre','invoice_reference','amount_cents'): a[key]=p[key]
                    if r.random()<.30: a['amount_cents']+=r.choice([-1,1])*max(1,abs(a['amount_cents'])//1000)
                    # exact repeated reference, sometimes slightly changed value
                    if a['posting_date']==p['posting_date'] and a['transaction_id']<p['transaction_id']:
                        # keep stable temporal order by choosing a later date where possible
                        d=date.fromisoformat(a['posting_date'])+timedelta(days=1)
                        a['posting_date']=min(d,epoch+timedelta(days=end-1)).isoformat()
            elif f=='frequency':
                # Crowd otherwise plausible purchases onto one of several suppliers/days.
                burst=active[(i%4)*7]; d=epoch+timedelta(days=start+((i%4)*11+9)%(end-start))
                a['supplier'],a['category'],a['cost_centre']=burst[:3]; a['posting_date']=d.isoformat()
                a['amount_cents']=round(burst[3]*math.exp(r.gauss(0,burst[4])))
            elif f=='multivariate':
                a['amount_cents']=round(a['amount_cents']*r.uniform(1.35,2.25)) or 1
                a['posting_delay_days']+=r.randrange(3,10)
                if r.random()<.5: a['cost_centre']=r.choice([x for x in CENTRES if x!=a['cost_centre']])
        rows.sort(key=lambda x:(x['posting_date'],x['transaction_id']))
        write_csv(root/f'{split}_transactions.csv',rows,FIELDS)
        write_csv(root/f'{split}_truth.csv',[truth[a['transaction_id']] for a in rows],('transaction_id','label','family','legitimate_unusual'))
        counts[split]={'rows':n,'signed_cents':sum(a['amount_cents'] for a in rows),'absolute_cents':sum(abs(a['amount_cents']) for a in rows),'credits':sum(a['amount_cents']<0 for a in rows)}
    manifest={'seed':seed,'counts':counts,'files':{p.name:sha(p) for p in sorted(root.glob('*.csv'))}}
    write_json(root/'manifest.json',manifest); return manifest

class History:
    def __init__(self):
        self.amounts=defaultdict(list); self.peer=defaultdict(list); self.category=defaultdict(Counter); self.centre=defaultdict(Counter); self.recent=defaultdict(deque); self.first={}; self.refs=set(); self.last=None; self.ids=set()
    def feature(self,a):
        if set(a)!=set(FIELDS): raise ValueError('Unexpected fields (truth or schema mismatch)')
        sid=a['supplier']; cat=a['category']; cc=a['cost_centre']; dt=date.fromisoformat(a['posting_date']); key=(dt,a['transaction_id'])
        if self.last is not None and key<=self.last: raise ValueError('Not strictly chronological')
        if a['transaction_id'] in self.ids: raise ValueError('Repeated transaction ID')
        val=int(a['amount_cents']); delay=int(a['posting_delay_days']); mag=abs(val); sign=int(val<0)
        if not val or delay<0: raise ValueError('Invalid amount or delay')
        h=self.amounts[(sid,sign)]; peer=self.peer[(cat,sign)]; n=sum(self.category[sid].values()); ref=h if len(h)>=5 else peer if len(peer)>=10 else []
        med=statistics.median(ref) if ref else mag; mad=statistics.median(abs(x-med) for x in ref) if ref else 0
        ratio=mag/max(med,1); z=min(30,abs(mag-med)/max(1.4826*mad,.1*med,100)) if ref else 0
        catprob=(self.category[sid][cat]+1)/(n+len(CATS)); ccprob=(self.centre[sid][cc]+1)/(n+len(CENTRES))
        q=self.recent[sid]
        while q and (dt-q[0]).days>=30: q.popleft()
        days=max(30,(dt-self.first.get(sid,dt)).days+1); freq=(len(q)+1)/(1+n*30/days)
        duplicate=int((sid,a['invoice_reference']) in self.refs); weekend=int(dt.weekday()>=5); monthend=int((dt+timedelta(days=3)).month!=dt.month)
        x=[math.log1p(mag/100),sign,weekend,monthend,delay,math.log1p(n),int(n==0),math.log(max(ratio,1e-8)),z,-math.log(catprob),-math.log(ccprob),freq,duplicate]
        # Conventional rules: use the same point-in-time information; no magic anomaly metadata.
        rule=3*duplicate+int(z>=4)+int(n>=10 and catprob<.05)+int(n>=10 and ccprob<.05)+int(delay>25)+int(weekend)+int(freq>3)
        robust=max(z,delay/10,2*max(0,freq-1))
        self.last=key; self.ids.add(a['transaction_id']); h.append(mag); peer.append(mag); self.category[sid][cat]+=1; self.centre[sid][cc]+=1; q.append(dt); self.first.setdefault(sid,dt); self.refs.add((sid,a['invoice_reference']))
        return x,rule,robust,mag,duplicate

def transform(rows,history):
    result=[history.feature(a) for a in rows]; x=np.array([r[0] for r in result],dtype=float)
    if not np.isfinite(x).all(): raise ValueError('Invalid features')
    return x,{k:np.array([r[i] for r in result],dtype=float) for i,k in enumerate(('rules','robust','materiality','duplicate'),1)}

def fit(x):
    """Only X; no labels or test input accepted."""
    scaler=RobustScaler().fit(x); scaled=scaler.transform(x)
    forest=IsolationForest(n_estimators=150,max_samples=256,contamination='auto',random_state=SEED,n_jobs=1).fit(scaled)
    lof=LocalOutlierFactor(n_neighbors=35,novelty=True,contamination='auto',n_jobs=1).fit(scaled)
    return scaler,forest,lof

def score(models,x,baseline):
    scaler,forest,lof=models; z=scaler.transform(x); out=dict(baseline)
    with threadpool_limits(limits=1):
        out['isolation_forest']=-forest.score_samples(z); out['lof']=-lof.score_samples(z)
    # Strict duplicate-control priority, then model score. Other mandatory flags remain visible.
    out['rules_plus_if']=out['isolation_forest']+2*out['duplicate']
    return {k:out[k] for k in CANDIDATES}

def ranking(rows,scores):
    # Neutral random IDs break tied rule scores reproducibly, not by truth or amount.
    return sorted(range(len(rows)),key=lambda i:(-float(scores[i]),rows[i]['transaction_id']))

def metrics(rows,truth,scores,budget=None,cutoff=None):
    ids=[a['transaction_id'] for a in rows]; lookup={a['transaction_id']:a for a in truth}
    if len(lookup)!=len(truth) or set(ids)!=set(lookup) or len(set(ids))!=len(ids): raise ValueError('Truth join mismatch')
    y=np.array([int(lookup[i]['label']) for i in ids]); legit=np.array([int(lookup[i]['legitimate_unusual']) for i in ids]); a=np.array([int(r['amount_cents']) for r in rows],dtype=np.int64)
    order=ranking(rows,scores); k=math.ceil(len(rows)*budget/100) if budget is not None else None
    if k is not None: chosen=order[:k]
    else:
        if cutoff is None: raise ValueError('Missing cutoff')
        chosen=[i for i in order if scores[i]>=cutoff]
    mask=np.zeros(len(rows),dtype=bool); mask[chosen]=True; hit=mask&(y==1); tp=int(hit.sum()); fp=int((mask&(y==0)).sum()); total=int(y.sum()); ratio=lambda n,d:float(n/d) if d else None
    fam={f:{'detected':int(sum(hit[i] and lookup[ids[i]]['family']==f for i in range(len(ids)))),'total':sum(lookup[i]['family']==f for i in ids)} for f in FAMILIES}
    return dict(rows=len(rows),anomalies=total,flagged=len(chosen),tp=tp,fp=fp,missed=total-tp,precision=ratio(tp,len(chosen)),recall=ratio(tp,total),average_precision=float(average_precision_score(y,scores)) if total else None,legitimate_unusual_flagged=int((mask&(legit==1)).sum()),legitimate_unusual_total=int(legit.sum()),flagged_signed_cents=int(a[mask].sum()),flagged_absolute_cents=int(np.abs(a[mask]).sum()),detected_anomaly_absolute_cents=int(np.abs(a[hit]).sum()),anomaly_absolute_cents=int(np.abs(a[y==1]).sum()),value_weighted_recall=ratio(np.abs(a[hit]).sum(),np.abs(a[y==1]).sum()),families=fam)
