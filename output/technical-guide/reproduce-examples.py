from pathlib import Path
import json,runpy
from backend.routers.job import _build_readiness
from backend.services.gap_priority import prioritize
from backend.routers.assessment import BANK
out=Path('output/technical-guide');out.mkdir(parents=True,exist_ok=True)
cases={
'No evidence':{},
'Profile only':{'user_skills':[{'name':'Python','level':'moderate'}]},
'Resume only':{'resume_text':'Python'},
'Written example only':{'interview_answers':{'Python project':'I developed a Python tool for processing files.'}},
'Profile and GitHub':{'user_skills':[{'name':'Python','level':'moderate'}],'github_evidence':'Python'},
'Weak level with GitHub':{'user_skills':[{'name':'Python','level':'weak'}],'github_evidence':'Python'},
'Explicit no familiarity':{'user_skills':[{'name':'Python','level':'moderate'}],'github_evidence':'Python','proficiency_answers':{'Python experience':'not familiar'}},
}
records=[]
for name,extra in cases.items():
 kwargs={'required':['Python'],'preferred':[],'user_skills':[],'resume_text':'','coding_stats':{},'jd_text':'Python required','job_title':'Python Developer'};kwargs.update(extra)
 result=_build_readiness(**kwargs)
 records.append({'case':name,'label':result['findings'][0]['candidate_status'] if 'findings' in result else None,'result':result})
(out/'executed-examples.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
print('Result keys:',list(records[0]['result']))
print('Question bank:',len(BANK),'items;',len({v['skill'] for v in BANK.values()}),'skills')
