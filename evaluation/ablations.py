"""Offline paired ablations with frozen classifier and human-annotated requirements.
Reads restricted evidence locally; never calls Gemini or external profile services.
"""
import argparse,hashlib,json
from pathlib import Path
from evaluation.study import validate,require,CONDITIONS
from backend.services.jd_parser import normalize_skill

def verify_snapshot(manifest,root):
    require(manifest.get('files'),'Source manifest has no files')
    for name,expected in manifest['files'].items():
        file=(root/name).resolve()
        require(file.is_relative_to(root.resolve()),'Manifest path escapes source root')
        require(file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest()==expected,'Frozen file changed: '+name)
    actual=hashlib.sha256(json.dumps(manifest['files'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    require(actual==manifest.get('snapshot_sha256'),'Invalid source manifest digest')

def run(study,manifest,root):
    cases=validate(study,adjudicated=False);verify_snapshot(manifest,root)
    require(study['build_snapshot_sha256']==manifest['snapshot_sha256'],'Study does not identify this snapshot')
    from backend.routers.job import _build_readiness
    conditions={name:[] for name in CONDITIONS}
    for case in cases:
        if case['split']!='test':continue
        evidence=case.get('candidate_evidence',{})
        require(isinstance(evidence.get('resume_text'),str) and evidence['resume_text'].strip(),case['id']+': actual resume evidence required')
        required=[];preferred=[]
        for item in case['items']:
            require(normalize_skill(item['skill']).casefold()==item['skill'].casefold(),'Use canonical skill names in study annotations')
            require(item.get('category') in {'required','preferred'},'Annotated required/preferred category missing')
            (required if item['category']=='required' else preferred).append({'name':item['skill']})
        for condition in CONDITIONS:
            options={'jd_text':case['jd'],'job_title':case.get('job_title','')}
            if condition!='resume_only':options['project_evidence']=evidence.get('project_evidence','')
            if condition=='full_evidence':options['github_evidence']=evidence.get('github_evidence','')
            coding=evidence.get('coding_stats',{}) if condition=='full_evidence' else {}
            result=_build_readiness(required,preferred,[],evidence['resume_text'],coding,**options)
            for finding in result['findings']:
                conditions[condition].append({'case_id':case['id'],'skill':next(i['skill'] for i in case['items'] if i['skill'].casefold()==finding['skill'].casefold()),'predicted':finding['candidate_status']})
    return {'build_snapshot_sha256':manifest['snapshot_sha256'],'evaluation_scope':'classification_given_annotated_requirements','model_used':None,'full_evidence_scope':'resume, project descriptions, authorised GitHub text and coding stats; excludes declarations, interview self-report and graded assessment in every condition','conditions':conditions}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('study');parser.add_argument('--manifest',required=True);parser.add_argument('--out',required=True);args=parser.parse_args()
    target=Path(args.out);require(not target.exists(),'Refusing to overwrite existing predictions')
    study=json.loads(Path(args.study).read_text(encoding='utf-8'));manifest=json.loads(Path(args.manifest).read_text(encoding='utf-8'))
    result=run(study,manifest,Path(__file__).resolve().parents[1]);target.write_text(json.dumps(result,indent=2),encoding='utf-8')
if __name__=='__main__':main()
