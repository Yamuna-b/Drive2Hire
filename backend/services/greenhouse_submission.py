"""Employer-authorized Greenhouse Job Board submission; secrets stay server-side."""
import os,re,hashlib,json,base64
import httpx
from fastapi import HTTPException
API='https://boards-api.greenhouse.io/v1/boards'
SUPPORTED={'input_text','textarea','multi_value_single_select','multi_value_multi_select'}

def configuration(job):
    board=os.getenv('GREENHOUSE_SUBMISSION_BOARD','').strip()
    key=os.getenv('GREENHOUSE_JOB_BOARD_API_KEY','').strip()
    if os.getenv('GREENHOUSE_SUBMISSION_AUTHORIZED','').lower()!='true' or not key or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',board):
        raise HTTPException(503,'Authorized Greenhouse submission is not configured. See docs/greenhouse-submission-setup.md.')
    source_key=job.get('index_key','').split(':')
    actual=source_key[1] if len(source_key)>=3 and source_key[0]=='greenhouse' else job.get('board',job.get('company'))
    if job.get('source')!='greenhouse' or actual!=board or not re.fullmatch(r'[0-9]+',str(job.get('id',''))):
        raise HTTPException(409,'This vacancy is not on the authorized Greenhouse board. Use employer-site handoff.')
    return board,str(job['id']),key

def schema_digest(form):
    return hashlib.sha256(json.dumps(form,sort_keys=True,separators=(',',':')).encode()).hexdigest()

async def fetch_form(job):
    board,job_id,_=configuration(job)
    try:
        async with httpx.AsyncClient(timeout=15,follow_redirects=False) as client:
            response=await client.get(f'{API}/{board}/jobs/{job_id}',params={'questions':'true'})
            response.raise_for_status();data=response.json()
    except (httpx.HTTPError,ValueError):raise HTTPException(502,'Employer form unavailable. No application was sent.')
    if str(data.get('id'))!=job_id:raise HTTPException(409,'Employer job identity changed.')
    groups=[];blocked=[]
    for question in data.get('questions',[]):
        fields=[]
        for f in question.get('fields',[]):
            name=f.get('name','');kind=f.get('type','')
            if kind in SUPPORTED and re.fullmatch(r'[A-Za-z0-9_]+',name):fields.append({'name':name,'type':kind,'values':f.get('values',[])})
            elif kind=='input_file' and name=='resume':fields.append({'name':'resume','type':'input_file','values':[]})
        if question.get('required') and not fields:blocked.append(question.get('label','Unsupported required field'))
        if fields:groups.append({'label':question.get('label','Answer'),'required':bool(question.get('required')),'fields':fields})
    for q in data.get('location_questions',[])+data.get('compliance',[]):
        if q.get('required'):blocked.append(q.get('label','Location or compliance question'))
    for q in (data.get('demographic_questions') or {}).get('questions',[]):
        if q.get('required'):blocked.append(q.get('label','Demographic question'))
    if any(x.get('requires_consent') or x.get('requires_processing_consent') or x.get('requires_retention_consent') for x in data.get('data_compliance',[])):
        blocked.append('Employer-specific privacy consent: complete on employer website')
    form={'board':board,'job_id':job_id,'endpoint':f'{API}/{board}/jobs/{job_id}','title':data.get('title',''),'groups':groups,'blocked':blocked,'notices':[re.sub('<[^>]+>',' ',data.get('ai_disclaimer','')).strip()] if data.get('ai_disclaimer') else []}
    return form

def validate_answers(form,answers,resume):
    missing=list(form['blocked']);accepted={}
    known={f['name']:f for q in form['groups'] for f in q['fields'] if f['type']!='input_file'}
    for name,value in answers.items():
        if name not in known:raise HTTPException(422,'Unknown employer field.')
        field=known[name]
        if field['type'].startswith('multi_value'):
            allowed={str(v['value']) for v in field['values']}
            values=value if isinstance(value,list) else [value]
            if field['type']=='multi_value_single_select' and len(values)>1:raise HTTPException(422,'Choose one answer.')
            if any(str(v) not in allowed for v in values if str(v)!=''):raise HTTPException(422,'Choose an employer-provided option.')
        elif not isinstance(value,str):raise HTTPException(422,'Enter a text answer.')
        if len(str(value))>5000:raise HTTPException(422,'Employer answer is too long.')
        if isinstance(value,str):value=value.strip()
        if value!='' and value!=[]:accepted[name]=value
    for q in form['groups']:
        present=any((f['name']=='resume' and resume.get('bytes_base64')) or f['name'] in accepted for f in q['fields'])
        if q['required'] and not present:missing.append(q['label'])
    # The provider does not validate required fields: enforce identity here too.
    for name in ['first_name','last_name','email']:
        if not str(accepted.get(name,'')).strip():missing.append(name.replace('_',' ').title())
    email=accepted.get('email','')
    if email and (not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or email.endswith(('@guest.invalid','@example.invalid'))):missing.append('Valid contact email')
    return accepted,list(dict.fromkeys(missing))

async def send(job,form,answers,resume):
    board,job_id,key=configuration(job)
    if form['board']!=board or form['job_id']!=job_id:raise HTTPException(409,'Employer destination changed.')
    accepted,missing=validate_answers(form,answers,resume)
    if missing:raise HTTPException(409,'Resolve the required employer fields before submitting.')
    raw=base64.b64decode(resume['bytes_base64'],validate=True)
    if hashlib.sha256(raw).hexdigest()!=resume['sha256']:raise HTTPException(409,'Resume integrity check failed.')
    # Repeated multi-select fields use Greenhouse's documented bracket notation.
    multipart=[(k+'[]' if isinstance(v,list) else k,(None,str(part))) for k,v in accepted.items() for part in (v if isinstance(v,list) else [v])]
    multipart.append(('resume',(resume['filename'],raw,resume['mime_type'])))
    async with httpx.AsyncClient(timeout=25,follow_redirects=False) as client:
        response=await client.post(f'{API}/{board}/jobs/{job_id}',auth=httpx.BasicAuth(key,''),files=multipart)
    return response
