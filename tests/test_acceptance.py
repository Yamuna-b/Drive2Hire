"""Account isolation and real persistence checks; set TEST_DATABASE_URL for PostgreSQL."""
import os
os.environ['DATABASE_URL'] = os.getenv('TEST_DATABASE_URL', 'sqlite:///tmp/acceptance.sqlite')
os.environ['DB_CREATE_TABLES'] = 'false'
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy import text
from backend.main import app
from backend.db.database import Base, engine, SessionLocal
from backend.models.user import User
from backend.models.auth_session import AuthSession
from backend.security import token_hash
import pytest

@pytest.fixture(scope='module')
def client():
    # This test database must be disposable. Never run against production.
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for email in ['alice@example.invalid', 'bob@example.invalid']:
            if not db.query(User).filter_by(email=email).first():
                db.add(User(name=email.split('@')[0],email=email))
        db.commit()
        for token,email in [('alice-test','alice@example.invalid'),('bob-test','bob@example.invalid')]:
            uid=db.query(User).filter_by(email=email).one().id
            db.merge(AuthSession(token_hash=token_hash(token),user_id=uid,expires_at=datetime.now(timezone.utc)+timedelta(hours=1)))
        db.commit()
    with TestClient(app) as c: yield c

def fixture_session(name='Fixture student',email=None):
    import secrets
    email=email or 'fixture-'+secrets.token_hex(8)+'@example.test'
    token=secrets.token_urlsafe(32)
    with SessionLocal() as db:
        user=db.query(User).filter_by(email=email).first()
        if user is None:user=User(name=name,email=email);db.add(user);db.flush()
        db.add(AuthSession(token_hash=token_hash(token),user_id=user.id,expires_at=datetime.now(timezone.utc)+timedelta(hours=1)));db.commit()
        return {'access_token':token,'user':{'id':user.id,'email':email}}

def identity(email):
    with SessionLocal() as db: return db.query(User).filter_by(email=email).one().id

def headers(token='alice-test'): return {'Authorization': f'Bearer {token}'}

def test_readiness(client):
    assert client.get('/health').json()['database']=='connected'
    assert client.get('/ready').status_code==200

def test_unauthenticated_and_foreign_access(client):
    alice=identity('alice@example.invalid'); bob=identity('bob@example.invalid')
    assert client.get(f'/qa/user/{alice}/skills').status_code==401
    for path in [f'/qa/user/{bob}/responses',f'/applications/user/{bob}/applications',f'/coding-session/user/{bob}/stats']:
        assert client.get(path,headers=headers()).status_code==403
    assert client.post('/qa/bulk-update-skills',headers=headers(),json={'user_id':bob,'skills':[]}).status_code==403

def test_qa_persistence(client):
    response=client.post('/qa/save-responses',headers=headers(),json=[{'skill_name':'Python','has_experience':True,'duration_bucket':'1-2 years'}])
    assert response.status_code==200,response.text
    engine.dispose() # A new connection must read committed data.
    uid=identity('alice@example.invalid')
    result=client.get(f'/qa/user/{uid}/skills',headers=headers())
    assert any(s['skill_name']=='Python' for s in result.json()['skills'])
    assert client.get(f'/qa/user/{identity("bob@example.invalid")}/skills',headers=headers('bob-test')).json()['skills']==[]

def test_application_persistence_and_ownership(client):
    uid=identity('alice@example.invalid')
    r=client.post('/applications/track',headers=headers(),json={'user_id':uid,'job_title':'Engineer','company':'Test Company','application_status':'applied','application_date':'2026-10-16T00:00:00'})
    assert r.status_code==200 and r.json().get('ok'),r.text
    app_id=r.json()['application_id']
    assert client.put(f'/applications/update/{app_id}',headers=headers('bob-test'),json={'user_id':uid,'application_id':app_id,'new_status':'offered'}).status_code==403
    engine.dispose()
    r=client.get(f'/applications/user/{uid}/applications',headers=headers())
    assert r.status_code==200 and r.json()['applications']

def test_upload_validation(client):
    assert client.post('/user/resume/upload',files={'file':('bad.pdf',b'not pdf')}).status_code==400
    assert client.post('/user/resume/upload',files={'file':('large.txt',b'x'*(5*1024*1024+1))}).status_code==413
    assert client.post('/user/resume/upload',files={'file':('cv.txt',b'Python and SQL')}).json()['ok']

def test_analysis_metadata(client):
    r=client.post('/job/analyse',json={'title':'Engineer','company':'Example','jd':'Required skills: Python, SQL. Preferred: Docker.'})
    assert r.status_code==200,r.text
    assert r.json()['analyzer_version']
    assert 'Server-Timing' in r.headers

def test_export_and_delete(client):
    r=client.get('/account/export',headers=headers('bob-test'))
    assert r.status_code==200
    assert 'auth_sessions' not in r.json()['records']
    assert client.delete('/account/me',headers=headers('bob-test')).json()['ok']
    assert client.get('/account/export',headers=headers('bob-test')).status_code==401

def test_expired_session(client):
    with SessionLocal() as db:
        uid=identity('alice@example.invalid')
        db.merge(AuthSession(token_hash=token_hash('expired'),user_id=uid,expires_at=datetime.now(timezone.utc)-timedelta(seconds=1))); db.commit()
    assert client.get('/account/export',headers=headers('expired')).status_code==401

def test_coding_session_json_dates(client):
    uid=identity('alice@example.invalid')
    r=client.post('/coding-session/session/log',headers=headers(),json={'user_id':uid,'platform':'leetcode','session_type':'practice','session_duration_minutes':15,'problems_solved':[{'platform':'leetcode','problem_id':'1','problem_name':'Two Sum','topic':'arrays','difficulty':'Easy','status':'accepted','solved_date':'2026-10-16T00:00:00'}]})
    assert r.status_code==200 and r.json().get('ok'),r.text
    assert client.get(f'/coding-session/user/{uid}/sessions',headers=headers()).json()['sessions']

def test_old_access_token_exchange_is_rejected(client):
    assert client.post('/auth/google',json={'access_token':'old-access-token'}).status_code==422


def test_guest_state_isolation(client):
    a=fixture_session('Demo')
    b=fixture_session('Demo')
    assert a['user']['id'] != b['user']['id']
    ah={'Authorization':'Bearer '+a['access_token']}
    bh={'Authorization':'Bearer '+b['access_token']}
    assert client.put('/account/state',headers=ah,json={'patch':{'projects':[{'title':'Test'}]}}).status_code==200
    assert client.get('/account/state',headers=ah).json()['state']['projects'][0]['title']=='Test'
    assert client.get('/account/state',headers=bh).json()['state']=={}
    assert client.put('/account/state',headers=ah,json={'patch':{'resumeText':'private'}}).status_code==422
    assert client.delete('/account/me',headers=ah).status_code==200
    assert client.delete('/account/me',headers=bh).status_code==200


def test_coach_fallback(client, monkeypatch):
    monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    r=client.post('/practice/coach',json={'skills':['Python'],'use_llm':True})
    assert r.status_code==200
    assert r.json()['fallback'] is True
    assert 'Python' in r.json()['questions'][0]


def test_gemini_evidence_validation(monkeypatch):
    import backend.services.llm_extraction as service
    monkeypatch.setattr(service,'generate_json',lambda *a:{'skills':[{'name':'Python','priority':'required','evidence_text':'Python required'}]})
    skills,meta=service.extract_skills('Python required')
    assert skills[0]['name']=='Python' and not meta['fallback']
    skills,meta=service.extract_skills('Java required')
    assert skills is None and meta['fallback']

def test_evidence_word_boundaries():
    from backend.routers.job import _build_readiness, _classify_category
    r=_build_readiness([{'name':'Java'}],[],[],'JavaScript developer',{})
    assert r['score']==0
    assert _classify_category('Git','Python Java required')=='tool'
    assert _classify_category('PostgreSQL','Python Java required')=='database'


def test_gemini_http_contract(monkeypatch):
    import backend.services.gemini as service
    captured={}
    class Response:
        def raise_for_status(self): pass
        def json(self): return {'candidates':[{'content':{'parts':[{'text':'{"questions":[],"recommendations":[]}'}]}}]}
    class Client:
        def __init__(self,**kwargs):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def post(self,url,**kwargs):captured.update(url=url,**kwargs);return Response()
    monkeypatch.setenv('GEMINI_API_KEY','test-secret')
    monkeypatch.setenv('GEMINI_MODEL','gemini-2.5-flash')
    monkeypatch.setattr(service.httpx,'Client',Client)
    assert service.generate_json('Test',{'skills':['Python']},{'type':'OBJECT'})['questions']==[]
    assert captured['url'].endswith('/gemini-2.5-flash:generateContent')
    assert captured['headers']['x-goog-api-key']=='test-secret'
    assert captured['json']['generationConfig']['responseMimeType']=='application/json'

def test_match_summary_agrees_with_readiness(client):
    r=client.post('/job/analyse',json={'title':'Engineer','jd':'Python and Docker required','project_evidence':'Built Python API'}).json()
    assert len(r['match']['weak']) == len(r['readiness']['weak_evidence'])
    assert r['match_percent']==r['readiness']['score']

def test_practice_scoring(client):
    items=client.get('/practice/assessment').json()['questions']
    assert len(items)>=29 and all('correct' not in item for item in items)
    result=client.post('/practice/assessment/grade',json={'answers':{'python-mutable':0,'sql-parameter':0}}).json()
    assert result['correct']==1 and result['attempted']==2 and result['score']==50
    assert client.post('/practice/assessment/grade',json={'answers':{}}).json()['score'] is None

def test_job_requirements_preview(client):
    r=client.post('/job/requirements',json={'jd':'Required Python and Git.'})
    assert r.status_code==200 and 'Python' in r.json()['skills']


def test_interview_recommendations(client):
    r=client.post('/job/analyse',json={'jd':'Python required','interview_answers':{'Describe Python project':'I have not used Python yet.'}})
    assert r.status_code==200
    assert r.json()['interview_answer_count']==1
    assert r.json()['personalized_coaching']['fallback']
    assert r.json()['readiness']['score']==0


def test_pasted_resume_parsing(client):
    r=client.post('/user/resume/text',json={'resume_text':'Built FastAPI services in Python and used Git.'})
    assert r.status_code==200 and 'Python' in r.json()['skills']


def test_public_evidence_state_persistence(client):
    values={'githubHandle':'octocat','githubRepos':[{'name':'example','languages':['Python']}],'candidatePreferences':{'roles':'Backend'},'jobInterviews':{'job1':{'answers':{'q':'answer'}}}}
    assert client.put('/account/state',headers=headers(),json={'patch':values}).status_code==200
    state=client.get('/account/state',headers=headers()).json()['state']
    assert all(state[k]==v for k,v in values.items())

def test_self_report_is_not_independent_verification(client):
    r=client.post('/job/analyse',json={'jd':'Python required','resume_text':'Python developer','user_skills':[{'name':'Python'}],'interview_answers':{'Describe Python project':'I built a Python project with tests.'}}).json()
    assert r['readiness']['findings'][0]['candidate_status']=='Partially Supported'
    assert r['readiness']['score']==50


def test_github_language_and_dependency_provenance(monkeypatch):
    import asyncio, base64
    import backend.services.github_evidence as service
    class Response:
        status_code=200
        links={}
        def __init__(self,data):self.data=data
        def json(self):return self.data
    class Client:
        def __init__(self,**kw):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def get(self,url,**kw):
            if url.endswith('/repos'):return Response([{'name':'app','owner':{'login':'demo'},'language':'JavaScript','html_url':'https://github.com/demo/app','pushed_at':'2026-10-16T00:00:00Z','fork':False}])
            if url.endswith('/languages'):return Response({'JavaScript':123,'CSS':12})
            if url.endswith('/contents'):return Response([{'name':'package.json'}])
            if url.endswith('/package.json'):return Response({'encoding':'base64','size':40,'content':base64.b64encode(b'{"dependencies":{"react":"1"}}').decode()})
            if url.endswith('/events/public'):return Response([{'type':'PushEvent','repo':{'name':'demo/app'},'created_at':'2026-10-16'}])
            raise AssertionError(url)
    monkeypatch.setattr(service.httpx,'AsyncClient',Client)
    r=asyncio.run(service.collect('demo'))
    assert r['top_repos'][0]['languages']==['JavaScript','CSS']
    assert r['top_repos'][0]['frameworks']==['react']
    assert 'declared dependencies' in r['top_repos'][0]['stack_sources'][1]
    assert r['activity']['events'][0]['type']=='PushEvent'


def test_codeforces_unavailable_history_is_unknown(monkeypatch):
    import asyncio
    import backend.services.platform_sync as service
    class Response:
        def __init__(self,status,data):self.status_code=status;self.data=data
        def json(self):return self.data
    class Client:
        def __init__(self,**kw):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def get(self,url):
            return Response(200,{'status':'OK','result':[{'rating':1000}]}) if 'user.info' in url else Response(503,{})
    monkeypatch.setattr(service.httpx,'AsyncClient',Client)
    r=asyncio.run(service.fetch_codeforces('demo'))
    assert r['ok'] and r['total_solved'] is None and not r['activity_available']


def test_codeforces_public_history_can_be_imported(monkeypatch):
    import asyncio
    import backend.services.platform_sync as service
    from backend.routers.progress import normalize_problem
    class Response:
        status_code=200
        def __init__(self,data):self.data=data
        def json(self):return self.data
    class Client:
        def __init__(self,**kw):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def get(self,url):
            if 'user.info' in url:return Response({'status':'OK','result':[{'rating':1500}]})
            return Response({'status':'OK','result':[{'id':7,'verdict':'OK','creationTimeSeconds':1790000000,'problem':{'contestId':100,'index':'A','name':'Example','rating':1200,'tags':['dp']}}]})
    monkeypatch.setattr(service.httpx,'AsyncClient',Client)
    result=asyncio.run(service.fetch_codeforces('demo'))
    problem=normalize_problem('codeforces',result['recent_activity'][0])
    assert result['total_solved']==1 and problem['problem_id']=='100-A'
    assert problem['submission_id']=='7' and problem['rating']==1200
    assert problem['difficulty']=='Unknown' and problem['topics']==['Dynamic Programming']
    assert problem['url']=='https://codeforces.com/problemset/problem/100/A'

def test_provider_outage_cooldown(monkeypatch):
    import httpx
    import backend.services.gemini as service
    monkeypatch.setenv('GEMINI_API_KEY','test-secret')
    monkeypatch.setenv('GEMINI_MODEL','test-model')
    for name,value in [('_retry_at',0),('_failed_model',None),('_last_error',None),('_last_checked',None)]:monkeypatch.setattr(service,name,value)
    class Client:
        def __init__(self,**kw):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def post(self,url,**kw):
            response=httpx.Response(503,request=httpx.Request('POST',url))
            response.raise_for_status()
    monkeypatch.setattr(service.httpx,'Client',Client)
    with pytest.raises(httpx.HTTPStatusError):service.generate_json('test',{}, {'type':'OBJECT'})
    assert '503' in service.status()['last_error']
    with pytest.raises(ValueError,match='cooldown'):service.generate_json('test',{}, {'type':'OBJECT'})

def test_explicit_job_facts(client):
    r=client.post('/job/analyse',json={'title':'Senior Backend Engineer L4','jd':'Python required. Relocation assistance provided.','skill_experience':{'Python':{'years':2.5,'confidence':'Strong','repository':'https://github.com/demo/api'}}}).json()
    assert r['seniority']=='Senior' and r['relocation']=='offered'
    assert r['skill_experience']['Python']['years']==2.5
    assert client.post('/job/analyse',json={'skill_experience':{'Python':{'years':-1}}}).status_code==422
    assert client.post('/job/analyse',json={'jd':'No relocation offered.'}).json()['relocation']=='not_offered'
    assert client.post('/job/analyse',json={'jd':'Python required.'}).json()['relocation'] is None


def test_inline_resume_structure_flags(client):
    result=client.post('/job/analyse',json={'jd':'Python required','resume_text':'Python engineer','resume_formatting':{'tables':2,'images':1,'columns':2}}).json()['resume_feedback']
    flags=[f for f in result['formatting_flags'] if f.get('source')=='uploaded document structure']
    assert len(flags)==3 and 'Python' in result['keyword_matches']


def test_verified_progress_import_isolated_and_idempotent(client,monkeypatch):
    from datetime import timezone
    import backend.routers.progress as progress
    a=fixture_session('Progress test');b=fixture_session('Other progress test')
    ah={'Authorization':'Bearer '+a['access_token']};bh={'Authorization':'Bearer '+b['access_token']}
    try:
        assert client.get('/progress/dashboard').status_code==401
        assert client.put('/progress/goal',headers=ah,json={'company':'Example','role':'Engineer','topics':['Arrays','Graphs'],'target_count':2}).status_code==200
        assert client.put('/progress/goal',headers=ah,json={'target_count':0}).status_code==422
        assert client.post('/progress/observe',headers=ah,json={'session_id':'test-obs','platform':'leetcode','problem_id':'/problems/two-sum/','title':'Two Sum','visible_seconds':120,'job_url':'https://example.invalid/job/1'}).status_code==200
        timestamp=int(datetime.now(timezone.utc).timestamp())+2
        async def fake_sync(handles):return {'ok':True,'stats':{'leetcode':{'ok':True,'total_solved':50,'topics':{'Array':5,'Graph':1},'recent_activity':[{'title':'Two Sum','titleSlug':'two-sum','id':'123','timestamp':str(timestamp),'difficulty':'Easy','tags':['Array','Hash Table']}]}}}
        monkeypatch.setattr(progress,'sync_handles',fake_sync)
        one=client.post('/progress/sync',headers=ah,json={'handles':{'leetcode':'demo'}});assert one.status_code==200,one.text
        assert one.json()['imported']==1
        assert client.post('/progress/sync',headers=ah,json={}).json()['imported']==0
        data=client.get('/progress/dashboard?job_topics=Arrays',headers=ah).json()
        assert data['imported_solved']==1 and data['problems'][0]['observed_minutes']==2
        assert data['sessions'][0]['solved']==1 and data['sessions'][0]['job_urls']==['https://example.invalid/job/1']
        assert next(t for t in data['matrix'] if t['topic']=='Arrays')['coverage_percent']==100
        assert next(t for t in data['matrix'] if t['topic']=='Graphs')['coverage_percent']==50
        assert client.get('/progress/dashboard',headers=bh).json()['imported_solved']==0
        uid=a['user']['id'];assert client.get(f'/coding-session/user/{uid}/stats',headers=ah).json()['total_solved']==1
    finally:
        client.delete('/account/me',headers=ah);client.delete('/account/me',headers=bh)


def test_topic_streak_and_unknown_measurements():
    from backend.routers.progress import build_dashboard
    from datetime import timezone
    result=build_dashboard({'codingProgress':{'problems':[{'difficulty':'Easy','topics':['dp'],'accepted_at':'2026-10-15T00:00:00+00:00'},{'difficulty':'Unknown','topics':['Graphs'],'accepted_at':'2026-10-14T00:00:00+00:00'}]}},now=datetime(2026,10,16,tzinfo=timezone.utc))
    assert result['streak']==2 and result['average_observed_minutes'] is None
    assert next(t for t in result['matrix'] if t['topic']=='Dynamic Programming')['count']==1


def test_company_structured_jobs_filter_company_and_expiry():
    from backend.services.company_profile import parse_postings,layers
    import json
    document='<script type="application/ld+json">'+json.dumps([{'@type':'JobPosting','title':'Engineer','hiringOrganization':{'name':'Demo Inc'},'validThrough':'2099-01-01','description':'Python and Docker required','baseSalary':{'currency':'USD','value':{'minValue':100000,'maxValue':120000,'unitText':'YEAR'}}},{'@type':'JobPosting','title':'Expired','hiringOrganization':{'name':'Demo'},'validThrough':'2020-01-01'},{'@type':'JobPosting','title':'Wrong company','hiringOrganization':{'name':'Other'}}])+'</script>'
    result=parse_postings(document,'Demo','https://example.invalid/jobs/1')
    assert len(result)==1 and result[0]['title']=='Engineer' and '100000' in result[0]['salary']
    assert layers(['React','FastAPI','AWS','Docker','PostgreSQL'])['Frontend']==['React']


def test_company_page_never_maps_recruiter_to_executive(client,monkeypatch):
    import backend.services.company_profile as profile
    async def fake(*args):return {'company_type':'Product-based','industry':'Software','locations':['Chennai'],'products_services':[],'leadership':[],'recruiter_contacts':[{'email':'careers@example.invalid'}],'typical_roles':[],'related_jobs':[],'sources':[],'fetched_at':'test','stack_layers':{},'warnings':[],'note':'Public sources only'}
    monkeypatch.setattr(profile,'enrich',fake)
    r=client.post('/company/from-page',json={'company_name':'Demo','job_title':'Engineer','jd':'Python required'})
    assert r.status_code==200,r.text
    assert not r.json()['leadership'] and r.json()['recruiter_contacts'][0]['email']=='careers@example.invalid'


def test_requirement_cache_is_bounded_by_job_and_returns_copies(monkeypatch):
    import backend.services.llm_extraction as service
    service._cache.clear()
    calls=[]
    def generate(*args):
        calls.append(args)
        return {'skills':[{'name':'Python','priority':'required','evidence_text':'Python required'}]}
    monkeypatch.setattr(service,'generate_json',generate)
    first,meta=service.extract_skills('Python required for this role')
    assert not meta['cache_hit']
    first[0]['name']='mutated'
    second,meta=service.extract_skills('Python required for this role')
    assert meta['cache_hit'] and second[0]['name']=='Python' and len(calls)==1
    service.extract_skills('Python required for a different role')
    assert len(calls)==2
    service._cache.clear()


def test_burst_limit_expires_and_keeps_identities_separate():
    from backend.services.request_limits import BurstLimiter
    limiter=BurstLimiter(capacity=2)
    assert limiter.allow('one',2,now=0)[0]
    assert limiter.allow('one',2,now=1)[0]
    assert not limiter.allow('one',2,now=2)[0]
    assert limiter.allow('two',2,now=2)[0]
    assert limiter.allow('one',2,now=61)[0]
    limiter.allow('three',2,now=62)
    assert len(limiter.buckets)==2


def test_progress_does_not_rank_missing_evidence_or_match_partial_slugs():
    from backend.routers.progress import build_dashboard,same_problem
    result=build_dashboard({})
    assert result['strongest']==[] and result['weakest']==[]
    assert same_problem('codeforces','100-A','https://codeforces.com/contest/100/problem/A')
    assert same_problem('codeforces','100-A','/problemset/problem/100/A')
    assert not same_problem('codeforces','100-A','/problemset/problem/1100/A')
    assert same_problem('leetcode','two-sum','/problems/two-sum/')
    assert not same_problem('leetcode','two-sum','/problems/two-sum-ii/')


def test_rate_identity_uses_validated_account_not_arbitrary_tokens(client):
    from backend.security import request_limit_identity
    expected='account:'+str(identity('alice@example.invalid'))
    assert request_limit_identity('Bearer alice-test','local')==expected
    with SessionLocal() as db:
        db.merge(AuthSession(token_hash=token_hash('alice-second-test'),user_id=identity('alice@example.invalid'),expires_at=datetime.now(timezone.utc)+timedelta(hours=1)))
        db.commit()
    assert request_limit_identity('Bearer alice-second-test','local')==expected
    assert request_limit_identity('Bearer fake-random-token','local')=='anonymous:local'


def test_uploaded_resume_automatically_organizes_detected_contents(client):
    content=b'SUMMARY\nBackend developer\nTECHNICAL SKILLS\nPython, FastAPI, PostgreSQL, Docker\nEDUCATION\nB.E. Computer Science\nPROJECTS\nPlacement API built using Python and FastAPI\nEXPERIENCE\nBackend intern\nCERTIFICATIONS\nPython course'
    response=client.post('/user/resume/upload',files={'file':('student.txt',content,'text/plain')})
    assert response.status_code==200,response.text
    result=response.json()
    assert 'Python' in result['skill_categories']['Programming languages']
    assert 'FastAPI' in result['skill_categories']['Backend and APIs']
    assert result['resume_sections']['education']=='B.E. Computer Science'
    assert result['resume_sections']['projects'].startswith('Placement API')
    assert result['resume_sections']['experience']=='Backend intern'
    assert 'achievements' not in result['resume_sections']


def test_yc_company_resolution_and_no_guessed_executive_titles():
    import json,html
    from backend.services.yc_company import parse_yc
    props={'company':{'name':'Example','batch':'W21','location':'Chennai, India','tags':['B2B','Recruiting'],'long_description':'A recruiting software platform.','one_liner':'Recruiting software','website':'https://example.invalid','founders':[{'full_name':'Example Founder','title':'Founder','is_active':True}]},'jobPostings':[{'companyName':'Example','title':'Engineer','url':'/companies/example/jobs/123-engineer','salaryRange':'INR 10-15 lakh','location':'Chennai','skills':['Python']}]}
    document='<div data-page="'+html.escape(json.dumps({'props':props}),quote=True)+'"></div>'
    result=parse_yc(document,'Example (YC W21)','https://www.ycombinator.com/companies/example')
    assert result['industry']=='B2B, Recruiting' and result['locations']==['Chennai, India']
    assert result['leadership'][0]['role']=='Founder'
    assert result['related_jobs'][0]['salary']=='INR 10-15 lakh'
    assert parse_yc(document,'Example (YC W22)','https://www.ycombinator.com/companies/example') is None
    assert parse_yc(document,'Other (YC W21)','https://www.ycombinator.com/companies/example') is None


def test_company_stack_excludes_soft_skills_and_boilerplate():
    from backend.services.company_profile import layers,clean_about,company_key
    result=layers(['Performance','Communication','Teamwork','Python','Next.js','SQL','Node.js','Agile Methodologies'])
    flattened=[skill for values in result.values() for skill in values]
    assert set(flattened)=={'Python','Next.js','SQL','Node.js'}
    assert clean_about('Details Stipend: Duration: Start Date: Responsibilities Requirements Nice to Have')==''
    assert company_key('Example (YC W21)')==company_key('Example')


def test_retired_password_and_guest_endpoints_preserve_existing_accounts(client):
    from backend.main import _analysis_limits
    _analysis_limits.buckets.clear()
    before=identity('alice@example.invalid')
    for route in ['register','login','guest','password']:
        assert client.post('/auth/'+route,json={}).status_code==410
    assert identity('alice@example.invalid')==before


def test_job_specific_assessment_ownership_and_grading(client):
    with SessionLocal() as db:
        for token,email in [('alice-test','alice@example.invalid'),('bob-test','bob@example.invalid')]:
            user=db.query(User).filter_by(email=email).first()
            if user is None:
                user=User(name='Assessment tester',email=email);db.add(user);db.flush()
            db.merge(AuthSession(token_hash=token_hash(token),user_id=user.id,expires_at=datetime.now(timezone.utc)+timedelta(hours=1)))
        db.commit()
    started=client.post('/practice/interview/start',headers=headers(),json={'skills':['Python','SQL','Git','Docker','React','Unknown skill'],'review':True})
    assert started.status_code==200,started.text
    attempt=started.json(); assert len(attempt['questions'])>3
    assert 'Unknown skill' in attempt['unassessed_skills']
    assert all('correct' not in q and 'explanation' not in q for q in attempt['questions'])
    payload={'attempt_id':attempt['attempt_id'],'answers':{q['id']:-1 for q in attempt['questions']}}
    assert client.post('/practice/interview/grade',headers=headers('bob-test'),json=payload).status_code==404
    assert client.post('/practice/interview/grade',headers=headers(),json={**payload,'answers':{}}).status_code==422
    graded=client.post('/practice/interview/grade',headers=headers(),json=payload)
    assert graded.status_code==200 and graded.json()['score']==0
    assert client.post('/practice/interview/grade',headers=headers(),json={**payload,'answers':{}}).json()==graded.json()
    result=client.post('/job/analyse',headers=headers(),json={'title':'Python developer','jd':'Python and SQL required. Git preferred.','interview_answers':{'Assessment reference':attempt['attempt_id']}})
    assert result.status_code==200,result.text
    assert result.json()['readiness']['assessment']['attempt_id']==attempt['attempt_id']
    foreign=client.post('/job/analyse',headers=headers('bob-test'),json={'jd':'Python required','interview_answers':{'Assessment reference':attempt['attempt_id']}})
    assert foreign.json()['readiness']['assessment'] is None
    assert client.put('/account/state',headers=headers(),json={'patch':{'technicalInterviews':{}}}).status_code==422


def test_weighted_priority_and_taxonomy_matching():
    from backend.services.gap_priority import prioritize
    from backend.services.skill_taxonomy import _same
    rows=[{'skill':'Python','category':'required','evidence':[],'status':'missing'}, {'skill':'SQL','category':'preferred','evidence':['resume','GitHub repositories'],'status':'matched'}]
    prioritize(rows,'Python required.\nBuild Python services.\nSQL preferred.','Python engineer')
    assert rows[0]['skill']=='Python' and rows[0]['priority_score']>rows[1]['priority_score']
    assert rows[0]['priority_components']['mention_count']==2
    assert _same('Python','Python (computer programming)')
    assert not _same('Java','JavaScript')


def test_required_ai_cannot_silently_fallback(client, monkeypatch):
    from backend.services import llm_extraction
    monkeypatch.setattr(llm_extraction,'extract_skills',lambda jd:(None,{'reason':'Provider unavailable','provider':'local_catalog','fallback':True}))
    assert client.post('/job/analyse',json={'jd':'Python required','require_llm':True}).status_code==422
    failed=client.post('/job/analyse',json={'jd':'Python required','use_llm':True,'require_llm':True})
    assert failed.status_code==503
    optional=client.post('/job/analyse',json={'jd':'Python required','use_llm':True})
    assert optional.status_code==200 and optional.json()['extraction']['fallback']


@pytest.mark.parametrize('language,low,high',[('Tamil',0x0b80,0x0bff),('Hindi',0x0900,0x097f),('Telugu',0x0c00,0x0c7f),('Bengali',0x0980,0x09ff)])
def test_complete_localized_assessment_and_feedback(client,language,low,high):
    from backend.routers.assessment import BANK
    localized=client.get('/practice/assessment',params={'language':language})
    assert localized.status_code==200,localized.text
    rows=localized.json()['questions']
    assert len(rows)==len(BANK)==29
    for row in rows:
        assert len(row['options'])==len(BANK[row['id']]['options'])
        assert any(low<=ord(c)<=high for c in row['question'])
        assert 'correct' not in row and 'explanation' not in row
    result=client.post('/practice/assessment/grade',json={'language':language,'answers':{key:q['correct'] for key,q in BANK.items()}}).json()
    assert result['score']==100
    assert all(any(low<=ord(c)<=high for c in r['explanation']) for r in result['results'])
    coach=client.post('/practice/coach',json={'language':language,'skills':['Python'],'use_llm':False}).json()
    assert coach['language']==language and coach['fallback']
    assert all(any(low<=ord(c)<=high for c in line) for line in coach['questions']+coach['recommendations'])


def test_interview_language_switch_keeps_attempt_and_grade(client):
    english=client.post('/practice/interview/start',headers=headers(),json={'skills':['Python','SQL'],'review':True}).json()
    tamil=client.post('/practice/interview/start',headers=headers(),json={'skills':['Python','SQL'],'language':'Tamil','attempt_id':english['attempt_id']}).json()
    assert tamil['attempt_id']==english['attempt_id']
    assert [q['id'] for q in tamil['questions']]==[q['id'] for q in english['questions']]
    assert tamil['questions'][0]['question']!=english['questions'][0]['question']
    graded=client.post('/practice/interview/grade',headers=headers(),json={'attempt_id':tamil['attempt_id'],'answers':{q['id']:-1 for q in tamil['questions']}}).json()
    assert graded['language']=='Tamil' and graded['score']==0
    assert any('அ'<=c<='௿' for c in graded['results'][0]['explanation'])
    assert client.post('/practice/interview/start',headers=headers(),json={'skills':['Python'],'language':'Unsupported'}).status_code==422


def test_multiple_project_choices(client):
    response=client.post('/job/analyse',json={'jd':'Python required','skill_experience':{'Python':{'years':1,'confidence':'Learning','repositories':['https://github.com/test/api','https://github.com/test/web']}}})
    assert response.status_code==200,response.text
    row=next(f for f in response.json()['readiness']['findings'] if f['skill']=='Python')
    assert len(row['linked_repositories'])==2


def test_voice_transcription_requires_consent_and_valid_audio(client,monkeypatch):
    from backend.routers import voice
    captured={}
    def generate(instruction,data,schema,audio):
        captured.update(data=data,audio=audio)
        return {'transcript':'எனது Python திட்டம்'}
    monkeypatch.setattr(voice,'generate_json',generate)
    audio=b'RIFF'+b'\x00'*4+b'WAVE'+b'\x00'*40
    h={**headers(),'Content-Type':'audio/wav','X-Audio-Consent':'true'}
    assert client.post('/practice/transcribe',content=audio,headers={'Content-Type':'audio/wav','X-Audio-Consent':'true'}).status_code==401
    assert client.post('/practice/transcribe',content=audio,headers={**headers(),'Content-Type':'audio/wav'}).status_code==422
    assert client.post('/practice/transcribe',headers=h,content=b'not audio').status_code==415
    result=client.post('/practice/transcribe?language=Tamil',headers=h,content=audio)
    assert result.status_code==200 and result.json()['transcript']=='எனது Python திட்டம்'
    assert captured['audio']==('audio/wav',audio) and captured['data']['language']=='Tamil'
    assert client.post('/practice/transcribe',headers=h,content=b'0'*(5*1024*1024+1)).status_code==413


def test_account_answer_memory_survives_logout_and_only_asks_new_skills(client):
    from backend.main import _analysis_limits
    _analysis_limits.buckets.clear()
    from backend.routers.assessment import BANK
    import secrets
    login={'email':'remember-'+secrets.token_hex(6)+'@example.test','password':'A persistent testing passphrase!'}
    created=fixture_session('Answer memory test',login['email'])
    h=headers(created['access_token'])
    try:
        started=client.post('/practice/interview/start',headers=h,json={'skills':['Python','SQL']}).json()
        ids=[q['id'] for q in started['questions']]
        assert len(ids)==4
        answers={key:BANK[key]['correct'] for key in ids};answers[ids[0]]=-2
        text='எனது அனுபவத்தில் வேறு அணுகுமுறையைப் பயன்படுத்தினேன்.'
        payload={'attempt_id':started['attempt_id'],'answers':answers,'other_answers':{ids[0]:text},'experience':{'Python':{'years':2,'confidence':'Comfortable','repositories':['https://github.com/test/api','https://github.com/test/web']}},'example':'I built a Python service.','preferences':{'roles':'Exploring roles','background':'Student','goals':'Learn Python'}}
        graded=client.post('/practice/interview/grade',headers=h,json=payload)
        assert graded.status_code==200,graded.text
        result=graded.json();assert result['score']==100 and result['attempted']==3
        assert next(r for r in result['results'] if r['id']==ids[0])['correct'] is None
        assert client.post('/auth/logout',headers=h).status_code==200
        assert client.get('/practice/interview/memory',headers=h).status_code==401
        logged=fixture_session('Answer memory test',login['email'])
        h=headers(logged['access_token']);engine.dispose()
        memory=client.get('/practice/interview/memory',headers=h).json()['memory']
        assert memory['questions'][ids[0]]['other_answer']==text
        assert len(memory['experience']['Python']['repositories'])==2
        reused=client.post('/practice/interview/start',headers=h,json={'skills':['Python','SQL'],'language':'Tamil'}).json()
        assert reused['questions']==[] and reused['reused_count']==4
        assert reused['example']=='I built a Python service.'
        assert reused['preferences']['roles']=='Exploring roles' and reused['preferences']['completedAt']
        assert client.post('/practice/interview/grade',headers=h,json={'attempt_id':reused['attempt_id'],'answers':{}}).json()['score']==100
        new=client.post('/practice/interview/start',headers=h,json={'skills':['Python','React']}).json()
        assert new['reused_count']==2 and all(q['skill']=='React' for q in new['questions'])
        review=client.post('/practice/interview/start',headers=h,json={'skills':['Python'],'review':True}).json()
        assert len(review['questions'])==2 and review['saved_answers'][ids[0]]['other_answer']==text
        assert client.put('/account/state',headers=h,json={'patch':{'interviewMemory':{}}}).status_code==422
        assert not client.get('/practice/interview/memory',headers=headers('bob-test')).json()['memory']['questions'].get(ids[0],{}).get('other_answer')==text
    finally:
        client.delete('/account/me',headers=h)
