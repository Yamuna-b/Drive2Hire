"""Controlled provider doubles only: no real applications are sent."""
import copy,secrets
from datetime import datetime,timezone,timedelta
import httpx,pytest
from tests.test_acceptance import client,fixture_session,headers,SessionLocal
from backend.models.opportunity_index import IndexedOpportunity
from backend.models.application_package import ApplicationPackage
from backend.services import greenhouse_submission as gh

@pytest.fixture(autouse=True)
def authorized(monkeypatch):
    monkeypatch.setenv('GREENHOUSE_SUBMISSION_AUTHORIZED','true')
    monkeypatch.setenv('GREENHOUSE_SUBMISSION_BOARD','authorized')
    monkeypatch.setenv('GREENHOUSE_JOB_BOARD_API_KEY','fixture-only-not-real')


def schema(job):
    return {'board':'authorized','job_id':job['id'],'endpoint':gh.API+'/authorized/jobs/'+job['id'],'title':job['title'],'blocked':[],'notices':[],'groups':[{'label':name,'required':True,'fields':[{'name':name,'type':'input_text','values':[]}]} for name in ['first_name','last_name','email']]+[{'label':'Resume','required':True,'fields':[{'name':'resume','type':'input_file','values':[]}]}]}


def prepare(client):
    session=fixture_session();h=headers(session['access_token']);jid=str(secrets.randbelow(10**12));key='greenhouse:authorized:'+jid;now=datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add(IndexedOpportunity(key=key,source_id='greenhouse:authorized',revision='r1',active=True,first_seen=now,last_checked=now,facts={'id':jid,'source':'greenhouse','title':'Python Intern','company':'authorized','description':'Python SQL','location':'Remote','mode':'handoff','url':'https://boards.greenhouse.io/authorized/jobs/'+jid}));db.commit()
    assert client.put('/opportunities/profile',headers=h,json={'name':'Test Student','education':'BSc','skills':['Python'],'projects':['Python API'],'availability':'Immediately','confirmed':True}).status_code==200
    out=client.post('/opportunities/prepare-batch',headers=h,json={'job_keys':[key,key,'missing-key']});assert out.status_code==200
    assert out.json()['prepared']==1 and len(out.json()['results'])==2 and out.json()['submitted']==0
    item=out.json()['results'][0]['application'];return h,key,item


def complete(client,h,item,monkeypatch):
    async def fetch(job):return schema(job)
    monkeypatch.setattr(gh,'fetch_form',fetch)
    out=client.post('/opportunities/queue/'+item['id']+'/greenhouse/form',headers=h);assert out.status_code==200
    assert out.json()['status']=='needs_input'
    out=client.put('/opportunities/queue/'+item['id']+'/greenhouse/answers',headers=h,json={'answers':{'first_name':'Test','last_name':'Student','email':'student@example.test'}});assert out.status_code==200
    item=out.json();assert item['status']=='ready_for_review'
    assert client.post('/opportunities/approve',headers=h,json={'applications':{item['id']:item['content_hash']}}).status_code==200
    return item


def test_batch_handoff_account_isolation_and_user_report(client):
    h,key,item=prepare(client);other=headers(fixture_session()['access_token']);url='/opportunities/queue/'+item['id']
    assert client.post(url+'/handoff',headers=h,json={'content_hash':item['content_hash']}).status_code==409
    assert client.post('/opportunities/approve',headers=h,json={'applications':{item['id']:item['content_hash']}}).status_code==200
    assert client.post(url+'/handoff',headers=other,json={'content_hash':item['content_hash']}).status_code==404
    out=client.post(url+'/handoff',headers=h,json={'content_hash':item['content_hash']});assert out.status_code==200 and out.json()['submitted'] is False
    out=client.post(url+'/outcome',headers=h,json={'outcome':'submitted'}).json()
    assert out['status']=='user_reported_submitted' and out['confirmation']['employer_receipt_verified'] is False
    assert client.put(url,headers=h,json={'availability':'Changed'}).status_code==409


def test_confirmed_provider_success_duplicate_and_foreign_access(client,monkeypatch):
    h,key,item=prepare(client);item=complete(client,h,item,monkeypatch);calls=[]
    async def send(*args):calls.append(1);return httpx.Response(200,headers={'x-request-id':'provider-fixture'})
    monkeypatch.setattr(gh,'send',send);url='/opportunities/queue/'+item['id']+'/greenhouse/submit';payload={'content_hash':item['content_hash']}
    assert client.post(url,headers=headers(fixture_session()['access_token']),json=payload).status_code==404
    out=client.post(url,headers=h,json=payload);assert out.status_code==200,out.text
    assert out.json()['status']=='submitted' and out.json()['confirmation']['provider_request_id']=='provider-fixture'
    assert client.post(url,headers=h,json=payload).json()['status']=='submitted' and len(calls)==1
    # A changed profile creates a different packet for the same job; durable guard still blocks a second send.
    assert client.put('/opportunities/profile',headers=h,json={'name':'Test Student','education':'BSc','skills':['Python'],'projects':['Another confirmed project'],'availability':'Immediately','confirmed':True}).status_code==200
    second=client.post('/opportunities/prepare',headers=h,json={'job_key':key}).json();assert second['id']!=item['id'];second=complete(client,h,second,monkeypatch)
    assert client.post('/opportunities/queue/'+second['id']+'/greenhouse/submit',headers=h,json={'content_hash':second['content_hash']}).status_code==409
    assert len(calls)==1


@pytest.mark.parametrize('mode',['timeout','server_error','rejection'])
def test_provider_outcome_classification(client,monkeypatch,mode):
    h,key,item=prepare(client);item=complete(client,h,item,monkeypatch)
    async def send(*args):
        if mode=='timeout':raise httpx.ReadTimeout('fixture')
        return httpx.Response(503 if mode=='server_error' else 422)
    monkeypatch.setattr(gh,'send',send);url='/opportunities/queue/'+item['id']+'/greenhouse/submit'
    out=client.post(url,headers=h,json={'content_hash':item['content_hash']});assert out.status_code==200
    assert out.json()['status']==('failed' if mode=='rejection' else 'outcome_unknown')
    assert out.json()['confirmation']['employer_receipt_verified'] is False
    assert client.post(url,headers=h,json={'content_hash':item['content_hash']}).status_code==409


@pytest.mark.parametrize('mode',['expired','changed_form','changed_answers'])
def test_approval_invalidations(client,monkeypatch,mode):
    h,key,item=prepare(client);item=complete(client,h,item,monkeypatch)
    if mode=='expired':
        with SessionLocal() as db:
            row=db.get(ApplicationPackage,item['id']);row.approved_until=datetime.now(timezone.utc)-timedelta(seconds=1);db.commit()
    elif mode=='changed_form':
        async def fetch(job):return {**schema(job),'title':'Changed form'}
        monkeypatch.setattr(gh,'fetch_form',fetch)
    else:
        client.put('/opportunities/queue/'+item['id']+'/greenhouse/answers',headers=h,json={'answers':{'first_name':'Other','last_name':'Student','email':'student@example.test'}})
    async def never(*args):raise AssertionError('Must not send without current approval')
    monkeypatch.setattr(gh,'send',never)
    assert client.post('/opportunities/queue/'+item['id']+'/greenhouse/submit',headers=h,json={'content_hash':item['content_hash']}).status_code==409


def test_unsupported_required_questions_cannot_be_approved(client,monkeypatch):
    h,key,item=prepare(client)
    async def fetch(job):return {**schema(job),'blocked':['Employer privacy consent requires hosted form']}
    monkeypatch.setattr(gh,'fetch_form',fetch)
    out=client.post('/opportunities/queue/'+item['id']+'/greenhouse/form',headers=h).json()
    assert out['status']=='needs_input'
    assert client.post('/opportunities/approve',headers=h,json={'applications':{item['id']:out['content_hash']}}).status_code==409


def test_provider_transport_uses_multipart_and_backend_basic_auth(monkeypatch):
    import asyncio
    from backend.services.application_resume import build_resume
    original=httpx.AsyncClient;calls=[]
    def handler(request):
        calls.append(request)
        assert request.url.host=='boards-api.greenhouse.io'
        assert request.headers['authorization'].startswith('Basic ')
        assert b'name="resume"' in request.content and b'name="first_name"' in request.content
        return httpx.Response(200)
    monkeypatch.setattr(gh.httpx,'AsyncClient',lambda **kwargs:original(transport=httpx.MockTransport(handler),**kwargs))
    job={'source':'greenhouse','company':'authorized','id':'123','title':'Intern'}
    doc=build_resume({'name':'Test Student','education':'BSc','skills':['Python'],'projects':[]},'student@example.test',['Python'])
    out=asyncio.run(gh.send(job,schema(job),{'first_name':'Test','last_name':'Student','email':'student@example.test'},doc))
    assert out.status_code==200 and len(calls)==1


def test_disabled_configuration_and_unknown_answers(monkeypatch):
    monkeypatch.delenv('GREENHOUSE_JOB_BOARD_API_KEY')
    from fastapi import HTTPException
    with pytest.raises(HTTPException):gh.configuration({'source':'greenhouse','id':'123','company':'authorized'})
    with pytest.raises(HTTPException):gh.validate_answers(schema({'id':'123','title':'Intern'}),{'invented_field':'value'},{})
