"""Render historical aggregate charts only. No training or evaluation."""
import csv, html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
with (ROOT/'results/aggregate_metrics.csv').open(encoding='utf-8',newline='') as f: rows=list(csv.DictReader(f))
names={'rules':'Traditional controls','robust':'Robust statistics','materiality':'Absolute-value ranking','isolation_forest':'Isolation Forest','lof':'LOF novelty','rules_plus_if':'Duplicate rules + IF'}
order=['rules','rules_plus_if','lof','isolation_forest','robust','materiality']
lookup={(r['split'],r['method'],int(r['budget_percent'])):r for r in rows}
def text(x,y,s,size=15,colour='#26343b',weight='400',anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{colour}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(str(s))}</text>'
def rect(x,y,w,h,fill): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{fill}"/>'
def make(name,title,subtitle,body,foot,height=505):
    p=ROOT/'charts'/name; p.parent.mkdir(exist_ok=True)
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" viewBox="0 0 960 {height}" role="img" aria-label="{html.escape(title)}"><title>{html.escape(title)}</title><rect width="960" height="{height}" fill="#ffffff"/><g font-family="Arial,Helvetica,sans-serif">'+text(36,37,'FINANCIAL ANOMALY INTELLIGENCE / RESEARCH',11,'#52666d','700')+text(36,75,title,26,weight='700')+text(36,102,subtitle,15,'#52666d')+body+text(36,height-20,foot,12,'#52666d')+'</g></svg>\n'
    p.write_text(svg,encoding='utf-8',newline='\n')
for name,title,key,maxv,fmt in [('budget-5.svg','Detection at equal investigation capacity','tp',72,lambda v:f'{v:.0f}/72'),('average-precision.svg','Overall ranked-list performance','average_precision',1,lambda v:f'{v:.2%}')]:
    body=rect(36,123,12,12,'#a4b0b4')+text(54,134,'Validation',13)+rect(162,123,12,12,'#237a75')+text(180,134,'Reserved final',13)
    for i,m in enumerate(order):
        y=155+50*i; body+=text(36,y+17,names[m],15,weight='600')
        for j,(stage,c) in enumerate([('validation','#a4b0b4'),('final','#237a75')]):
            v=float(lookup[stage,m,5][key]); bw=v/maxv*560; yy=y+19*j
            body+=rect(278,yy,560,12,'#edf0f1')+rect(278,yy,bw,12,c)+text(286+bw,yy+11,fmt(v),12)
    make(name,title,'2,400 records per split | 72 injected anomalies | 120 reviews per method',body,'Historical synthetic study. Average precision is not precision at a fixed budget.')
body=''
for j,b in enumerate([1,3,5,10]):body+=text(380+j*145,142,f'{b}% / {b*24}',14,weight='700',anchor='middle')
for i,m in enumerate(order):
    y=160+i*47;body+=text(36,y+25,names[m],15,weight='600')
    for j,b in enumerate([1,3,5,10]):
        v=int(lookup['final',m,b]['tp']);x=320+j*145; body+=rect(x,y,120,37,'#e1efed' if v==max(int(lookup['final',a,b]['tp']) for a in order) else '#f0f3f4')+text(x+60,y+25,f'{v}/72',16,weight='700',anchor='middle')
make('review-budget.svg','The preferred method depends on review capacity','Reserved final split | injected cases identified | column labels: budget / reviews',body,'Highlighted cells indicate the highest observed hit count at each budget; not a new model selection.')
