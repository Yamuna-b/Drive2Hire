"""Strict study records, independent agreement and paired condition reporting.
No records are generated and no missing annotation is inferred from code.
"""
import argparse,hashlib,json,re
from collections import Counter
from pathlib import Path
from evaluation.metrics import CLASSES,scores
CONDITIONS=('resume_only','resume_projects','full_evidence')

def require(condition,message):
    if not condition:raise ValueError(message)
def validate(study,adjudicated=True):
    require(study.get('schema_version')==1,'Unsupported study schema')
    require(study.get('record_kind')=='collected_research','Only explicitly collected research records may produce a study report')
    require(re.fullmatch(r'[0-9a-f]{64}',study.get('build_snapshot_sha256','')),'Identify the frozen build snapshot')
    annotators=study.get('annotators',[])
    require(len(annotators)>=2 and len(set(annotators))==len(annotators),'At least two distinct independent annotators required')
    require(study.get('rubric_version'),'Record rubric version')
    cases=study.get('cases',[]);require(cases,'No collected cases supplied')
    ids=set();groups={};annotated=Counter()
    for case in cases:
        cid=case.get('id');require(cid and cid not in ids,'Missing/duplicate case ID');ids.add(cid)
        require(case.get('split') in {'development','test'},f'{cid}: explicit development/test split required')
        require(case.get('profile_consent_record') and case.get('source_permission_record'),f'{cid}: consent/source permission references required')
        require(case.get('job_id') and case.get('profile_id') and case.get('jd'),f'{cid}: job, profile and text required')
        text_hash=hashlib.sha256(case['jd'].strip().encode()).hexdigest()
        for group in ('job:'+case['job_id'],'profile:'+case['profile_id'],'text:'+text_hash):
            require(group not in groups or groups[group]==case['split'],f'{cid}: cross-split leakage for {group}')
            groups[group]=case['split']
        items=case.get('items',[]);require(items,f'{cid}: no annotated requirements')
        names=set()
        for item in items:
            skill=item.get('skill','').strip();require(skill and skill.casefold() not in names,f'{cid}: empty/duplicate skill');names.add(skill.casefold())
            labels=item.get('independent_labels',{})
            require(set(labels)==set(annotators),f'{cid}/{skill}: incomplete independent annotations')
            require(all(label in CLASSES for label in labels.values()),f'{cid}/{skill}: invalid label')
            decision=item.get('adjudication',{})
            if adjudicated:require(decision.get('label') in CLASSES and decision.get('reviewer') and decision.get('reason'),f'{cid}/{skill}: adjudication record required')
            require(isinstance(item.get('evidence_refs'),list),f'{cid}/{skill}: evidence provenance list required')
            annotated[case['split']]+=1
    require(annotated['test']>0,'No held-out test instances')
    return cases

def agreement(cases,annotators):
    counts=[Counter(item['independent_labels'].values()) for case in cases for item in case['items']]
    n=len(annotators);total=len(counts)
    observed=sum(sum(v*(v-1) for v in row.values())/(n*(n-1)) for row in counts)/total
    proportions={c:sum(row[c] for row in counts)/(total*n) for c in CLASSES}
    expected=sum(p*p for p in proportions.values())
    return {'items':total,'annotators':n,'pairwise_agreement':observed,'fleiss_kappa':(observed-expected)/(1-expected) if expected<1 else None,'note':'Undefined kappa for a degenerate one-class marginal. Agreement is pre-adjudication and does not establish mastery validity.'}

def classification(pairs):
    matrix={a:{b:0 for b in CLASSES} for a in CLASSES}
    for gold,predicted in pairs:matrix[gold][predicted]+=1
    per={}
    for c in CLASSES:
        tp=matrix[c][c];fp=sum(matrix[a][c] for a in CLASSES if a!=c);fn=sum(matrix[c][b] for b in CLASSES if b!=c)
        per[c]={**scores(tp,fp,fn),'support':sum(matrix[c].values())}
    total=len(pairs)
    return {'instances':total,'accuracy':sum(matrix[c][c] for c in CLASSES)/total,'macro_f1':sum(v['f1'] for v in per.values())/len(CLASSES),'weighted_f1':sum(v['f1']*v['support'] for v in per.values())/total,'per_class':per,'confusion_matrix':matrix,'uncertainty_note':'Instances share jobs/profiles; do not interpret an independent-instance interval as cluster-valid.'}

def report(study,predictions):
    cases=validate(study);test=[c for c in cases if c['split']=='test'];expected={(c['id'],i['skill']) for c in test for i in c['items']}
    require(predictions.get('build_snapshot_sha256')==study['build_snapshot_sha256'],'Prediction build differs from study')
    require(predictions.get('evaluation_scope')=='classification_given_annotated_requirements','Declare the classification-only input boundary')
    results={};correctness={}
    for condition in CONDITIONS:
        rows=predictions.get('conditions',{}).get(condition,[]);mapping={}
        for row in rows:
            key=(row.get('case_id'),row.get('skill'));require(key not in mapping,'Duplicate prediction')
            require(row.get('predicted') in CLASSES,'Invalid prediction label');mapping[key]=row['predicted']
        require(set(mapping)==expected,f'{condition}: missing/extra held-out predictions')
        pairs=[];correctness[condition]={}
        for case in test:
            for item in case['items']:
                key=(case['id'],item['skill']);gold=item['adjudication']['label'];pred=mapping[key];pairs.append((gold,pred));correctness[condition][key]=gold==pred
        results[condition]=classification(pairs)
    base=correctness['resume_only'];paired={}
    for condition in CONDITIONS[1:]:
        other=correctness[condition]
        paired[condition]={'baseline_wrong_condition_right':sum(not base[k] and other[k] for k in expected),'baseline_right_condition_wrong':sum(base[k] and not other[k] for k in expected),'accuracy_difference':results[condition]['accuracy']-results['resume_only']['accuracy']}
    return {'scope':'held-out classification given human-annotated requirements; not extraction or end-to-end skill validation','build_snapshot_sha256':study['build_snapshot_sha256'],'cases':len(test),'profiles':len({c['profile_id'] for c in test}),'jobs':len({c['job_id'] for c in test}),'agreement':agreement(test,study['annotators']),'conditions':results,'paired_comparisons':paired,'warnings':['Heuristic labels measure available evidence, not competence.','No hiring, fairness or time-saving conclusion follows from these metrics.','Reference fields are author records; the validator cannot verify consent authenticity or annotator independence.']}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('study');parser.add_argument('--predictions');parser.add_argument('--out',required=True);args=parser.parse_args()
    study=json.loads(Path(args.study).read_text(encoding='utf-8'));cases=validate(study,adjudicated=bool(args.predictions))
    result=report(study,json.loads(Path(args.predictions).read_text(encoding='utf-8'))) if args.predictions else {'status':'records structurally valid','agreement':agreement([c for c in cases if c['split']=='test'],study['annotators'])}
    target=Path(args.out);require(not target.exists(),'Refusing to overwrite an existing research result; choose a new path')
    target.write_text(json.dumps(result,indent=2),encoding='utf-8')
if __name__=='__main__':main()
