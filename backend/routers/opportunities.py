"""Permitted public discovery, factual packages, exact approvals and demo execution."""
import hashlib,json,secrets,re,html,os
from datetime import datetime,timezone,timedelta
from urllib.parse import urlparse
import httpx
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.models.user import User
from backend.models.user_state import UserState
from backend.models.application_package import ApplicationPackage,DemoReceipt
from backend.security import current_user_id
router=APIRouter()
def demo_enabled():return os.getenv('ENABLE_DEMO_APPLICATIONS','').lower()=='true'

def stamp():return datetime.now(timezone.utc)
def digest(packet):return hashlib.sha256(json.dumps(packet,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def safe_url(value):
    url=urlparse(value)
    if url.scheme!='https' or not url.hostname or url.username or url.password:raise HTTPException(422,'Application links must use HTTPS.')
    return value
class Master(BaseModel):
    name:str=Field(min_length=1,max_length=150)
    education:str=Field(min_length=1,max_length=2000)
    skills:list[str]=Field(default_factory=list,max_length=100)
    projects:list[str]=Field(default_factory=list,max_length=20)
    roles:str=Field(default='',max_length=300)
    location:str=Field(default='',max_length=300)
    availability:str=Field(default='',max_length=300)
    contact_email:str=Field(default='',max_length=254)
    first_name:str=Field(default='',max_length=100)
    last_name:str=Field(default='',max_length=100)
    phone:str=Field(default='',max_length=60)
    confirmed:bool=False
@router.get('/profile')
def profile(user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=db.get(UserState,user_id);return {'profile':(row.data if row else {}).get('masterProfile'),'profile_hash':digest((row.data if row else {}).get('masterProfile',{}))}
@router.put('/profile')
def save_profile(request:Master,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    if not request.confirmed:raise HTTPException(422,'Confirm these facts before preparing applications.')
    if request.contact_email and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',request.contact_email):raise HTTPException(422,'Enter a valid contact email.')
    if request.contact_email.lower().endswith(('@guest.invalid','@example.invalid')):raise HTTPException(422,'Use your real contact email for applications.')
    if any(len(s)>200 for s in request.skills) or any(len(p)>2000 for p in request.projects):raise HTTPException(422,'Profile fields are too long.')
    db.query(User).filter_by(id=user_id).with_for_update().one();row=db.get(UserState,user_id)
    if row is None:row=UserState(user_id=user_id,data={},version=0);db.add(row)
    row.data={**row.data,'masterProfile':request.model_dump()};row.version+=1;db.commit();return {'ok':True}
class JobFilters(BaseModel):
    roles:str=Field(default='',max_length=1000)
    location:str=Field(default='',max_length=1000)
    job_type:str=Field(default='',pattern='^(|internship|full-time|part-time|contract)$')
    experience:str=Field(default='',pattern='^(|entry|junior|mid|senior)$')
    work_mode:str=Field(default='',pattern='^(|remote|hybrid|on-site)$')
    refresh_minutes:int=Field(default=30,ge=30,le=60)

@router.get('/filters')
def get_filters(user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=db.get(UserState,user_id)
    return {'filters':(row.data if row else {}).get('jobFilters',JobFilters().model_dump())}

@router.put('/filters')
def save_filters(request:JobFilters,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    if request.refresh_minutes not in (30,60):raise HTTPException(422,'Choose 30 or 60 minutes.')
    db.query(User).filter_by(id=user_id).with_for_update().one()
    row=db.get(UserState,user_id)
    if row is None:row=UserState(user_id=user_id,data={},version=0);db.add(row)
    row.data={**row.data,'jobFilters':request.model_dump()};row.version+=1;db.commit()
    return {'ok':True,'filters':request.model_dump()}

class Discovery(BaseModel):
    source:str=Field(pattern='^(demo|greenhouse|lever|adzuna)$')
    board:str=Field(default='',max_length=100)
    query:str=Field(default='',max_length=200)
    location:str=Field(default='',max_length=200)
    country:str=Field(default='in',pattern='^[a-z]{2}$')
@router.post('/discover')
async def discover(request:Discovery,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    if request.source=='demo' and not demo_enabled():raise HTTPException(403,'Demo vacancies are available only in developer testing mode.')
    if request.source=='demo':jobs=[{'id':'demo-python','title':'Python Developer Intern','company':'Drive2Hire Demo Employer','location':'Remote','description':'Python SQL Git. Demonstration vacancy only.','url':'https://demo.drive2hire.invalid/jobs/python','mode':'demo'},{'id':'demo-web','title':'Frontend Developer Intern','company':'Drive2Hire Demo Employer','location':'Remote','description':'JavaScript React Git. Demonstration vacancy only.','url':'https://demo.drive2hire.invalid/jobs/web','mode':'demo'}]
    else:
        if request.source in {'greenhouse','lever'} and not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',request.board):raise HTTPException(422,'Enter an employer board identifier.')
        try:
            async with httpx.AsyncClient(timeout=15,follow_redirects=False) as client:
                if request.source=='greenhouse':
                    res=await client.get(f'https://boards-api.greenhouse.io/v1/boards/{request.board}/jobs',params={'content':'true'});res.raise_for_status();jobs=[{'id':str(j['id']),'title':j['title'],'company':request.board,'location':(j.get('location') or {}).get('name',''),'description':html.unescape(re.sub('<[^>]+>',' ',j.get('content','')))[:20000],'url':j['absolute_url'],'mode':'handoff'} for j in res.json().get('jobs',[])]
                elif request.source=='lever':
                    res=await client.get(f'https://api.lever.co/v0/postings/{request.board}',params={'mode':'json'});res.raise_for_status();jobs=[{'id':j['id'],'title':j['text'],'company':request.board,'location':j.get('categories',{}).get('location',''),'description':j.get('descriptionPlain','')[:20000],'url':j['applyUrl'],'mode':'handoff'} for j in res.json()]
                else:
                    if not os.getenv('ADZUNA_APP_ID') or not os.getenv('ADZUNA_APP_KEY'):raise HTTPException(503,'Adzuna developer credentials have not been configured. Choose an employer board or demo.')
                    res=await client.get(f'https://api.adzuna.com/v1/api/jobs/{request.country}/search/1',params={'app_id':os.environ['ADZUNA_APP_ID'],'app_key':os.environ['ADZUNA_APP_KEY'],'what':request.query,'where':request.location,'results_per_page':20});res.raise_for_status();jobs=[{'id':str(j['id']),'title':j['title'],'company':j.get('company',{}).get('display_name',''),'location':j.get('location',{}).get('display_name',''),'description':j.get('description','')[:20000],'url':j['redirect_url'],'mode':'handoff'} for j in res.json().get('results',[])]
        except httpx.HTTPError:raise HTTPException(502,'This job source is unavailable. Please try again later.')
    row=db.get(UserState,user_id);master=(row.data if row else {}).get('masterProfile',{});skills=master.get('skills',[]);output=[];seen=set()
    for job in jobs:
        key=(job['company'].casefold(),job['title'].casefold(),job['location'].casefold())
        if key in seen:continue
        seen.add(key)
        if request.query and not any(t in (job['title']+' '+job['description']).casefold() for t in request.query.casefold().split()):continue
        if request.location and request.location.casefold() not in job['location'].casefold():continue
        try:safe_url(job['url'])
        except HTTPException:continue
        job['source']=request.source;job['matched_skills']=[s for s in skills if s.casefold() in job['description'].casefold()];job['eligibility']='Not confirmed: check education, availability and employer criteria.';output.append(job)
    output.sort(key=lambda j:len(j['matched_skills']),reverse=True)
    # Snapshot discovered destinations server-side; prepare accepts an ID only.
    if row is None:row=UserState(user_id=user_id,data={},version=0);db.add(row)
    row.data={**row.data,'discoveredJobs':{j['source']+':'+j['id']:j for j in output[:50]}};row.version+=1;db.commit()
    return {'jobs':output[:50],'source':request.source,'fetched_at':stamp().isoformat(),'attribution':'Jobs by Adzuna' if request.source=='adzuna' else request.source}
class Prepare(BaseModel):job_key:str=Field(max_length=200)
def get_package(id,user_id,db):
    row=db.query(ApplicationPackage).filter_by(id=id,user_id=user_id).with_for_update().first()
    if not row:raise HTTPException(404,'Application package not found')
    if row.packet['job'].get('mode')=='demo' and not demo_enabled():raise HTTPException(403,'Demo packages are available only in developer testing mode.')
    return row
def view(row):return {'id':row.id,'packet':row.packet,'content_hash':row.content_hash,'status':row.status,'confirmation':row.confirmation}
@router.post('/prepare')
def prepare(request:Prepare,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=db.get(UserState,user_id);data=row.data if row else {};master=data.get('masterProfile',{});job=data.get('discoveredJobs',{}).get(request.job_key)
    if not master.get('confirmed'):raise HTTPException(422,'Confirm your master profile first.')
    if not job:
        from backend.models.opportunity_index import IndexedOpportunity
        indexed=db.get(IndexedOpportunity,request.job_key)
        if indexed and indexed.active:
            if stamp()-indexed.last_checked.replace(tzinfo=timezone.utc)>timedelta(hours=2):raise HTTPException(409,'This listing needs a fresh source check before preparation.')
            from backend.services.opportunity_matching import mentions
            job={**indexed.facts,'index_key':indexed.key,'index_revision':indexed.revision,'matched_skills':[skill for skill in master['skills'] if mentions(skill,indexed.facts.get('description',''))],'eligibility':'Check employer eligibility and experience requirements.'}
    if not job:raise HTTPException(404,'Refresh opportunities before preparing this job.')
    if job.get('mode')=='demo' and not demo_enabled():raise HTTPException(403,'Demo application preparation is disabled.')
    user=db.get(User,user_id);skills=sorted(master['skills'],key=lambda s:s not in job['matched_skills'])
    from backend.services.application_resume import build_resume
    contact=master.get('contact_email') or ('' if user.email.endswith(('@guest.invalid','@example.invalid')) else user.email)
    document=build_resume(master,contact,skills)
    packet={'job':job,'destination':'Drive2Hire controlled demo portal' if job['mode']=='demo' else job['url'],'resume':document,'answers':{'name':master['name'],'email':contact,'availability':master['availability']},'missing':['Confirm availability'] if not master['availability'] else [],'declarations':[],'eligibility':job['eligibility']}
    if job['mode']!='demo' and not contact:packet['missing'].append('Confirm contact email in your application profile')
    packet['resume_changes']={'kind':'Presentation only','skill_order_changed':skills!=master['skills'],'facts_added':False,'original_upload_changed':False}
    content_hash=digest(packet)
    existing=db.query(ApplicationPackage).filter_by(user_id=user_id,content_hash=content_hash).first()
    if existing:return view(existing)
    package=ApplicationPackage(id=secrets.token_urlsafe(24),user_id=user_id,packet=packet,content_hash=content_hash,status='needs_input' if packet['missing'] else 'ready_for_review');db.add(package);db.commit();return view(package)
@router.get('/queue')
def queue(user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    return {'applications':[view(r) for r in db.query(ApplicationPackage).filter_by(user_id=user_id).all() if r.packet['job'].get('mode')!='demo' or demo_enabled()]}
class Selection(BaseModel):
    applications:dict[str,str]=Field(min_length=1,max_length=20)
@router.post('/approve')
def approve(request:Selection,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    rows=[get_package(id,user_id,db) for id in sorted(request.applications)]
    for row in rows:
        if row.status not in {'ready_for_review','approved'} or row.packet['missing']:raise HTTPException(409,'Resolve missing information and review each selected application.')
        if request.applications[row.id]!=row.content_hash:raise HTTPException(409,'An application changed. Review it again.')
    for row in rows:row.approved_hash=row.content_hash;row.approved_until=stamp()+timedelta(minutes=15);row.status='approved'
    db.commit();return {'ok':True,'approved':len(rows)}
class Edit(BaseModel):
    availability:str=Field(max_length=300)
@router.put('/queue/{id}')
def edit(id:str,request:Edit,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=get_package(id,user_id,db)
    if row.status in {'submitting','submitted','outcome_unknown','user_reported_submitted'}:raise HTTPException(409,'This application cannot be changed after execution starts.')
    missing=[] if request.availability.strip() else ['Confirm availability']
    if row.packet['job'].get('mode')!='demo' and not row.packet['answers'].get('email'):missing.append('Confirm contact email in your application profile')
    if row.packet.get('employer_form'):
        from backend.services.greenhouse_submission import validate_answers
        _,missing=validate_answers(row.packet['employer_form'],row.packet.get('employer_answers',{}),row.packet['resume'])
    row.packet={**row.packet,'answers':{**row.packet['answers'],'availability':request.availability},'missing':missing};row.content_hash=digest(row.packet);row.approved_hash=None;row.approved_until=None;row.status='needs_input' if row.packet['missing'] else 'ready_for_review';db.commit();return view(row)
@router.post('/execute')
def execute(request:Selection,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    rows=[get_package(id,user_id,db) for id in sorted(request.applications)]
    for row in rows:
        if row.packet['job'].get('mode')=='demo' and not demo_enabled():raise HTTPException(403,'Demo submission is disabled.')
        key=row.packet['job'].get('index_key')
        if key and row.status!='submitted':
            from backend.models.opportunity_index import IndexedOpportunity
            indexed=db.get(IndexedOpportunity,key)
            if not indexed or not indexed.active or indexed.revision!=row.packet['job'].get('index_revision') or stamp()-indexed.last_checked.replace(tzinfo=timezone.utc)>timedelta(hours=2):raise HTTPException(409,'The listing changed or needs a fresh check. Prepare and review it again.')
        if row.status=='submitted' and row.content_hash==request.applications[row.id]:continue
        if row.status!='approved' or row.approved_hash!=row.content_hash or request.applications[row.id]!=row.content_hash or not row.approved_until or row.approved_until.replace(tzinfo=timezone.utc)<=stamp():raise HTTPException(409,'Review and approve the exact application again before sending.')
    for row in rows:
        if row.status=='submitted':continue
        if row.packet['job']['mode']!='demo':row.status='manual_handoff';continue
        # Own controlled receiver and package update commit together: retries cannot duplicate.
        receipt=db.get(DemoReceipt,row.id)
        if not receipt:receipt=DemoReceipt(package_id=row.id,user_id=user_id,confirmation_id=secrets.token_urlsafe(16),content_hash=row.content_hash);db.add(receipt)
        row.status='submitted';row.confirmation={'id':receipt.confirmation_id,'receiver':'Drive2Hire demo portal; no employer received this application','content_hash':row.content_hash,'received_at':stamp().isoformat()}
    db.commit();return {'applications':[view(row) for row in rows]}

# Automatic feed reads a shared index; no external request on each student visit.
@router.get('/feed')
def feed(user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    from backend.models.opportunity_index import IndexedOpportunity,OpportunitySource
    from backend.services.opportunity_matching import match
    row=db.get(UserState,user_id);state=row.data if row else {};decisions=state.get('opportunityDecisions',{});output=[]
    for job in db.query(IndexedOpportunity).filter_by(active=True).order_by(IndexedOpportunity.last_checked.desc()).limit(1000):
        if job.facts.get('mode')=='demo' or job.facts.get('source')=='demo':continue
        if decisions.get(job.key,{}).get('action')=='dismissed' and decisions[job.key].get('revision')==job.revision:continue
        result=match(job.facts,state)
        if result is None:continue
        checked=job.last_checked.replace(tzinfo=timezone.utc)
        output.append({**job.facts,**result,'key':job.key,'revision':job.revision,'first_seen_at':job.first_seen.isoformat(),'last_checked_at':checked.isoformat(),'stale':stamp()-checked>timedelta(hours=2),'saved':decisions.get(job.key,{}).get('action')=='saved'})
    output.sort(key=lambda j:(j['stale'],j['category']=='needs_clarification',-len(j['reasons'])))
    sources=db.query(OpportunitySource).all()
    return {'jobs':output[:50],'configured_sources':len(sources),'sources':[{'id':s.id,'last_success':s.last_success.isoformat() if s.last_success else None,'unavailable':s.failures>0} for s in sources],'profile_confirmed':bool(state.get('masterProfile',{}).get('confirmed'))}
class Decision(BaseModel):
    action:str=Field(pattern='^(saved|dismissed)$')
@router.put('/feed/{job_key}/decision')
def decision(job_key:str,request:Decision,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    from backend.models.opportunity_index import IndexedOpportunity
    job=db.get(IndexedOpportunity,job_key)
    if job is None:raise HTTPException(404,'Opportunity not found')
    db.query(User).filter_by(id=user_id).with_for_update().one();row=db.get(UserState,user_id)
    if row is None:row=UserState(user_id=user_id,data={},version=0);db.add(row)
    row.data={**row.data,'opportunityDecisions':{**row.data.get('opportunityDecisions',{}),job_key:{'action':request.action,'revision':job.revision}}};row.version+=1;db.commit();return {'ok':True}

# Resume choice is package-specific; never overwrites the browser's original file.
def replace_attachment(row,document):
    if row.status in {'submitting','submitted','outcome_unknown','user_reported_submitted'}:raise HTTPException(409,'This application cannot be changed after execution starts.')
    original=row.packet.get('generated_resume') or row.packet['resume']
    row.packet={**row.packet,'generated_resume':original,'resume':document}
    row.content_hash=digest(row.packet);row.approved_hash=None;row.approved_until=None
    row.status='needs_input' if row.packet['missing'] else 'ready_for_review'

from fastapi import UploadFile,File
@router.put('/queue/{id}/resume')
async def upload_package_resume(id:str,file:UploadFile=File(...),user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    import base64
    from pathlib import PurePosixPath
    from starlette.concurrency import run_in_threadpool
    from backend.routers.resume import _text_from_upload
    row=get_package(id,user_id,db)
    if row.status in {'submitting','submitted','outcome_unknown','user_reported_submitted'}:raise HTTPException(409,'This application cannot be changed after execution starts.')
    filename=PurePosixPath((file.filename or '').replace('\\','/')).name
    filename=re.sub(r'[\x00-\x1f\x7f]','',filename)[:180]
    extension=filename.rsplit('.',1)[-1].lower()
    mime={'pdf':'application/pdf','docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document','txt':'text/plain; charset=utf-8'}
    if extension not in mime:raise HTTPException(422,'Choose a PDF, DOCX or UTF-8 TXT resume.')
    data=await file.read(2*1024*1024+1)
    if not data or len(data)>2*1024*1024:raise HTTPException(413,'Choose a nonempty resume no larger than 2 MiB.')
    if extension=='pdf' and not data.startswith(b'%PDF-'):raise HTTPException(422,'This file is not a PDF.')
    if extension=='docx' and not data.startswith(b'PK'):raise HTTPException(422,'This file is not a DOCX.')
    try:
        if extension=='txt':data.decode('utf-8',errors='strict')
        content=(await run_in_threadpool(_text_from_upload,filename,data)).strip()
    except HTTPException:raise
    except Exception:raise HTTPException(422,'The resume could not be read. Choose a valid unencrypted PDF, DOCX or UTF-8 TXT.')
    if not content:raise HTTPException(422,'No readable resume text was found.')
    document={'filename':filename,'mime_type':mime[extension],'bytes_base64':base64.b64encode(data).decode(),'sha256':hashlib.sha256(data).hexdigest(),'content':content[:80000],'preview_truncated':len(content)>80000,'origin':'user_upload'}
    replace_attachment(row,document);db.commit();return view(row)

@router.post('/queue/{id}/resume/generated')
def restore_generated_resume(id:str,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=get_package(id,user_id,db);document=row.packet.get('generated_resume')
    if not document:raise HTTPException(409,'This package already uses its prepared resume.')
    replace_attachment(row,document);db.commit();return view(row)

class ResumeSelection(BaseModel):
    profile_hash:str=Field(pattern='^[a-f0-9]{64}$')
    skills:list[str]=Field(default_factory=list,max_length=100)
    project_indices:list[int]=Field(default_factory=list,max_length=20)
@router.put('/queue/{id}/resume/selection')
def select_resume_content(id:str,request:ResumeSelection,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    from backend.services.application_resume import build_resume
    row=get_package(id,user_id,db)
    db.query(User).filter_by(id=user_id).with_for_update().one()
    state=db.get(UserState,user_id);master=(state.data if state else {}).get('masterProfile',{})
    if not master.get('confirmed'):raise HTTPException(422,'Confirm your profile before preparing a resume.')
    if digest(master)!=request.profile_hash:raise HTTPException(409,'Your profile changed. Reopen the content choices and review again.')
    if len(set(request.skills))!=len(request.skills) or any(skill not in master.get('skills',[]) for skill in request.skills):raise HTTPException(422,'Select only skills from your confirmed profile.')
    projects=master.get('projects',[])
    if len(set(request.project_indices))!=len(request.project_indices) or any(index<0 or index>=len(projects) for index in request.project_indices):raise HTTPException(422,'Select valid projects from your confirmed profile.')
    tailored={**master,'projects':[projects[index] for index in request.project_indices]}
    document=build_resume(tailored,db.get(User,user_id).email,request.skills);document['origin']='confirmed_selection'
    replace_attachment(row,document)
    row.packet={**row.packet,'resume_selection':{'profile_hash':request.profile_hash,'skills':request.skills,'project_indices':request.project_indices},'resume_changes':{'kind':'Confirmed content selection','facts_added':False,'original_upload_changed':False}}
    row.content_hash=digest(row.packet);db.commit();return view(row)


class PrepareBatch(BaseModel):
    job_keys:list[str]=Field(min_length=1,max_length=20)

@router.post('/prepare-batch')
def prepare_batch(request:PrepareBatch,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    """Prepare selected vacancies; each result is explicit and safe to retry."""
    if any(not key or len(key)>200 for key in request.job_keys):
        raise HTTPException(422,'Select valid job identifiers.')
    results=[]
    for key in dict.fromkeys(request.job_keys):
        try:
            item=prepare(Prepare(job_key=key),user_id,db)
            results.append({'job_key':key,'ok':True,'application':item})
        except HTTPException as error:
            db.rollback()
            results.append({'job_key':key,'ok':False,'status_code':error.status_code,'detail':error.detail})
    return {'results':results,'prepared':sum(result['ok'] for result in results),'submitted':0}

class HandoffRequest(BaseModel):
    content_hash:str=Field(min_length=64,max_length=64)

@router.post('/queue/{id}/handoff')
def begin_handoff(id:str,request:HandoffRequest,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=get_package(id,user_id,db)
    if row.packet['job'].get('mode')=='demo':raise HTTPException(409,'Use the controlled demo workflow for demo vacancies.')
    if row.status not in {'approved','handoff_opened'} or row.packet['missing']:
        raise HTTPException(409,'Review and confirm the exact materials before opening this application.')
    if request.content_hash!=row.content_hash or row.approved_hash!=row.content_hash or digest(row.packet)!=row.content_hash or not row.approved_until or row.approved_until.replace(tzinfo=timezone.utc)<=stamp():
        raise HTTPException(409,'Materials or approval changed. Review and confirm again.')
    key=row.packet['job'].get('index_key')
    if key:
        from backend.models.opportunity_index import IndexedOpportunity
        listing=db.get(IndexedOpportunity,key)
        if not listing or not listing.active or listing.revision!=row.packet['job'].get('index_revision') or stamp()-listing.last_checked.replace(tzinfo=timezone.utc)>timedelta(hours=2):
            raise HTTPException(409,'The listing changed or needs a fresh source check.')
    destination=safe_url(row.packet['destination'])
    if not row.confirmation or row.confirmation.get('kind')!='manual_handoff':
        row.confirmation={'kind':'manual_handoff','opened_at':stamp().isoformat(),'content_hash':row.content_hash,'employer_receipt_verified':False}
    row.status='handoff_opened';db.commit()
    return {'url':destination,'status':row.status,'submitted':False,'employer_receipt_verified':False}

class HandoffOutcome(BaseModel):
    outcome:str=Field(pattern='^(submitted|not_submitted|unknown)$')
    note:str=Field(default='',max_length=1000)

@router.post('/queue/{id}/outcome')
def record_handoff_outcome(id:str,request:HandoffOutcome,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=get_package(id,user_id,db)
    if row.status not in {'handoff_opened','user_reported_submitted','outcome_unknown'}:
        raise HTTPException(409,'Open the reviewed employer application before reporting an outcome.')
    # Unknown outcomes remain blocked from automated execution or blind retries.
    row.status={'submitted':'user_reported_submitted','not_submitted':'ready_for_review','unknown':'outcome_unknown'}[request.outcome]
    row.confirmation={'kind':'user_reported','outcome':request.outcome,'reported_at':stamp().isoformat(),'note':request.note,'employer_receipt_verified':False,'handoff':row.confirmation}
    row.approved_hash=None;row.approved_until=None;db.commit()
    return view(row)


class EmployerAnswers(BaseModel):
    answers:dict[str,str|list[str]]=Field(default_factory=dict,max_length=100)

@router.post('/queue/{id}/greenhouse/form')
async def greenhouse_form(id:str,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    from backend.services import greenhouse_submission as gh
    row=get_package(id,user_id,db)
    if row.status in {'submitting','submitted','outcome_unknown','user_reported_submitted'}:raise HTTPException(409,'This application has already started execution.')
    form=await gh.fetch_form(row.packet['job'])
    answers=row.packet.get('employer_answers',{})
    names={f['name'] for q in form['groups'] for f in q['fields']}
    answers={k:v for k,v in answers.items() if k in names}
    saved=db.get(UserState,user_id);contact=(saved.data if saved else {}).get('masterProfile',{})
    reusable={'email':row.packet['answers'].get('email',''),'first_name':contact.get('first_name',''),'last_name':contact.get('last_name',''),'phone':contact.get('phone','')}
    for name,value in reusable.items():
        if name in names and name not in answers and value:answers[name]=value
    accepted,missing=gh.validate_answers(form,answers,row.packet['resume'])
    row.packet={**row.packet,'employer_form':form,'employer_answers':accepted,'missing':missing}
    row.content_hash=digest(row.packet);row.approved_hash=None;row.approved_until=None;row.status='needs_input' if missing else 'ready_for_review';db.commit();return view(row)

@router.put('/queue/{id}/greenhouse/answers')
def greenhouse_answers(id:str,request:EmployerAnswers,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    from backend.services import greenhouse_submission as gh
    row=get_package(id,user_id,db)
    if row.status in {'submitting','submitted','outcome_unknown','user_reported_submitted'}:raise HTTPException(409,'This application has already started execution.')
    form=row.packet.get('employer_form')
    if not form:raise HTTPException(409,'Load the employer form first.')
    accepted,missing=gh.validate_answers(form,request.answers,row.packet['resume'])
    row.packet={**row.packet,'employer_answers':accepted,'missing':missing};row.content_hash=digest(row.packet);row.approved_hash=None;row.approved_until=None;row.status='needs_input' if missing else 'ready_for_review';db.commit();return view(row)

@router.post('/queue/{id}/greenhouse/submit')
async def greenhouse_submit(id:str,request:HandoffRequest,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    from backend.services import greenhouse_submission as gh
    row=get_package(id,user_id,db)
    if row.status=='submitted' and row.content_hash==request.content_hash and (row.confirmation or {}).get('kind')=='greenhouse_api_acknowledgment':return view(row)
    if row.status!='approved' or row.approved_hash!=row.content_hash or request.content_hash!=row.content_hash or digest(row.packet)!=row.content_hash or not row.approved_until or row.approved_until.replace(tzinfo=timezone.utc)<=stamp():raise HTTPException(409,'Review and approve this exact application before submitting.')
    form=row.packet.get('employer_form')
    if not form or row.packet['missing']:raise HTTPException(409,'Complete the employer form first.')
    fresh=await gh.fetch_form(row.packet['job'])
    if gh.schema_digest(fresh)!=gh.schema_digest(form):raise HTTPException(409,'Employer form changed. Reload it and approve the new content.')
    _,missing=gh.validate_answers(form,row.packet.get('employer_answers',{}),row.packet['resume'])
    if missing:raise HTTPException(409,'Complete all required employer fields.')
    from backend.models.application_package import EmployerSubmission
    from sqlalchemy.exc import IntegrityError
    guard_key=digest({'user':user_id,'board':form['board'],'job_id':form['job_id']})
    db.add(EmployerSubmission(key=guard_key,package_id=row.id))
    try:db.flush()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'This vacancy was already sent, is sending, or has an uncertain outcome. Do not retry blindly.')
    # Atomic claim prevents two workers or double clicks from sending twice.
    claimed=db.query(ApplicationPackage).filter_by(id=row.id,user_id=user_id,status='approved',content_hash=request.content_hash,approved_hash=request.content_hash).filter(ApplicationPackage.approved_until>stamp()).update({'status':'submitting'},synchronize_session=False)
    if claimed!=1:db.rollback();raise HTTPException(409,'This application is already executing.')
    db.commit();db.refresh(row)
    try:
        response=await gh.send(row.packet['job'],form,row.packet['employer_answers'],row.packet['resume'])
    except HTTPException:
        row.status='failed';db.query(EmployerSubmission).filter_by(key=guard_key).delete();db.commit();raise
    except (httpx.HTTPError,ValueError,KeyError):
        row.status='outcome_unknown';row.confirmation={'kind':'unknown','receiver':'Greenhouse Job Board API','employer_receipt_verified':False};db.commit();return view(row)
    if 200<=response.status_code<300:
        row.status='submitted';row.confirmation={'kind':'greenhouse_api_acknowledgment','receiver':'Greenhouse Job Board API','http_status':response.status_code,'received_at':stamp().isoformat(),'content_hash':row.content_hash,'provider_request_id':response.headers.get('x-request-id','')[:200],'employer_receipt_verified':True,'scope':'API accepted the request; no hiring decision or recruiter review is implied'}
    elif 400<=response.status_code<500:
        db.query(EmployerSubmission).filter_by(key=guard_key).delete()
        row.status='failed';row.confirmation={'kind':'provider_rejection','http_status':response.status_code,'employer_receipt_verified':False}
    else:
        row.status='outcome_unknown';row.confirmation={'kind':'unknown','http_status':response.status_code,'employer_receipt_verified':False}
    row.approved_hash=None;row.approved_until=None;db.commit();return view(row)
