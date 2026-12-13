"""Reproducible extraction and four-class metrics. No invented benchmark data."""
import argparse, json, math
from pathlib import Path
from backend.services.jd_parser import normalize_skill, parse_jd
CLASSES=['Supported','Partially Supported','Unverified','Missing']
def ratio(a,b): return a/b if b else 0.0
def scores(tp,fp,fn):
    p=ratio(tp,tp+fp);r=ratio(tp,tp+fn)
    return {'precision':p,'recall':r,'f1':ratio(2*p*r,p+r),'tp':tp,'fp':fp,'fn':fn}
def evaluate(rows):
    if not rows: raise ValueError('Dataset is empty')
    counts=[0,0,0]; baseline=[0,0,0]; matrix={a:{b:0 for b in CLASSES} for a in CLASSES}
    class_count=0
    for row in rows:
        gold={normalize_skill(s).lower() for s in row['gold_skills']}
        predicted={normalize_skill(s).lower() for s in row['predicted_skills']}
        for target,pred in [(counts,predicted),(baseline,{normalize_skill(s['name']).lower() for bucket in ['mandatory_skills','nice_to_have_skills'] for s in parse_jd(row['jd'])[bucket]})]:
            target[0]+=len(gold & pred);target[1]+=len(pred-gold);target[2]+=len(gold-pred)
        for pair in row.get('classifications',[]):
            a,b=pair['gold'],pair['predicted']
            if a not in CLASSES or b not in CLASSES: raise ValueError('Unknown classification label')
            matrix[a][b]+=1; class_count+=1
    per={}
    for c in CLASSES:
        tp=matrix[c][c];fp=sum(matrix[a][c] for a in CLASSES if a!=c);fn=sum(matrix[c][b] for b in CLASSES if b!=c)
        per[c]={**scores(tp,fp,fn),'support':sum(matrix[c].values())}
    correct=sum(matrix[c][c] for c in CLASSES)
    accuracy=ratio(correct,class_count)
    # Wilson interval for classification accuracy; independent-instance assumption.
    if class_count:
        z=1.96;n=class_count;den=1+z*z/n
        center=(accuracy+z*z/(2*n))/den
        half=z*math.sqrt(accuracy*(1-accuracy)/n+z*z/(4*n*n))/den
        ci=[center-half,center+half]
    else: ci=None
    return {'postings':len(rows),'extraction_micro':scores(*counts),'catalog_baseline_micro':scores(*baseline),
      'classification_instances':class_count,'per_class':per,'confusion_matrix':matrix,
      'macro_f1':sum(v['f1'] for v in per.values())/4 if class_count else None,
      'weighted_f1':sum(v['f1']*v['support'] for v in per.values())/class_count if class_count else None,
      'accuracy':accuracy if class_count else None,'accuracy_wilson_95':ci}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('dataset');p.add_argument('--out',required=True);a=p.parse_args()
    rows=[json.loads(line) for line in Path(a.dataset).read_text(encoding='utf-8').splitlines() if line.strip()]
    Path(a.out).write_text(json.dumps(evaluate(rows),indent=2),encoding='utf-8')
