"""Developer-time translation of public UI labels only; no student data is read."""
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from backend import config
from backend.services.gemini import generate_json
LABELS='''Home|Job|Company|Coding|Settings|Connected|Continue with Google|Your placement workspace|Profile overview|Edit profile|Last analyzed page|Applications|Saved jobs|Browse Jobs|Re-analyze|View details|Account|Sign out|Resume|Upload resume (PDF/DOCX/TXT):|Extracted resume text|Delete resume|Coding profiles|Save & sync profile URLs|Privacy & Consent|Export my data|Delete server account|Delete all local data|Quick guide|Show me around|Your saved answers|Review or update answers|Interview language|Connected GitHub account|GitHub profile URL or username|Connect & refresh GitHub|Back|Next|Close|Finish|Your application profile|Name|Education|Skills (comma separated)|Confirmed project descriptions (one per line)|Target roles|Preferred location|Availability|I confirm these facts are accurate.|Save confirmed profile|Find opportunities|Job source|Demo jobs — review workflow|Greenhouse employer board|Lever employer board|Employer board identifier|Role keywords|Location filter|Find & prepare shortlist|Application queue|Review application|Download prepared resume|I reviewed this exact application|Availability answer|Update answer|Continue on employer website|Approve selected applications|Send approved demo / open handoffs|Refresh queue|Your learning path|Skill to practise|Start learning|Learn|Try it|Check my progress|Your exercise answer|Refresh stats|Practice|Open practice questions|Check my answers|Correct|Review|GitHub projects|Practice activity|Topic coverage dashboard|Optional private GitHub projects|Authorize GitHub App|Load authorized repositories|Save selected repositories|Disconnect and delete private evidence|Keep your existing workspace|Link this workspace to Google|Welcome to Drive2Hire|Your account|Set up your profile|Upload your resume|Connect your projects|Connect your coding profiles|Choose your language|Your answers are remembered|Allow job-page reading|Understand a job|Get to know the company|Build your skills|You are ready|Refresh insights|Company overview|Roles and published salary bands|Leadership and public recruiting contacts|Related company job listings|Review extracted requirements|Analyze this page|Use microphone|Other answer|I don’t know yet'''.split('|')
def build(language):
    output={}
    for start in range(0,len(LABELS),20):
        batch=LABELS[start:start+20]
        schema={'type':'OBJECT','properties':{'labels':{'type':'ARRAY','items':{'type':'STRING'}}},'required':['labels']}
        result=generate_json('Translate these student-facing interface labels into the requested language, preserving meaning and order. Return exactly one translated string for each input. Keep product names and programming names unchanged. No commentary.',{'language':language,'labels':batch},schema)['labels']
        if len(result)!=len(batch) or any(not isinstance(s,str) or not s.strip() for s in result):raise ValueError('Translation count mismatch')
        output.update(zip(batch,result))
    print(language+' labels generated',flush=True)
    return language,output
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=4) as pool:translations=dict(pool.map(build,['Tamil','Hindi','Telugu','Bengali']))
    target=Path('extension/side_panel/ui-locales.json');target.write_text(json.dumps(translations,ensure_ascii=False,indent=2),encoding='utf-8')
