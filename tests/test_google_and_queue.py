"""Mock provider boundaries; real two-account Google testing is still required."""
from tests.test_acceptance import client,fixture_session,headers,SessionLocal
import pytest,secrets
from urllib.parse import urlparse,parse_qs
from datetime import datetime,timedelta,timezone
from fastapi import HTTPException
from backend.main import _analysis_limits
from backend.models.google_identity import GoogleChallenge
from backend.models.application_package import ApplicationPackage,DemoReceipt
from backend.security import token_hash

@pytest.fixture(autouse=True)
def limits(monkeypatch):
    _analysis_limits.buckets.clear()
    monkeypatch.setenv('ENABLE_DEMO_APPLICATIONS','true')

def google_login(client,monkeypatch,subject,email,link=None,invalid=False):
    from backend.routers import auth
    monkeypatch.setenv('GOOGLE_CLIENT_ID','test-client');monkeypatch.setenv('GOOGLE_CLIENT_SECRET','test-only');monkeypatch.setenv('GOOGLE_REDIRECT_URIS','https://fixture.chromiumapp.org/google')
    begun=client.post('/auth/google/start',headers=headers(link) if link else {},json={'redirect_uri':'https://fixture.chromiumapp.org/google','link_existing':bool(link)})
    assert begun.status_code==200,begun.text
    data=begun.json();params=parse_qs(urlparse(data['authorization_url']).query)
    assert params['scope']==['openid email profile'];assert params['code_challenge_method']==['S256']
    monkeypatch.setattr(auth,'exchange_code',lambda code,challenge:'mock-provider-token')
    def verify(raw):
        if invalid:raise HTTPException(401,'Invalid token')
        return {'sub':subject,'email':email,'name':'Fixture student','nonce':params['nonce'][0]}
    monkeypatch.setattr(auth,'verify_identity',verify)
    return client.post('/auth/google',json={'state':data['state'],'code':'mock-code'}),data

def test_first_returning_isolation_logout_and_no_email_merge(client,monkeypatch):
    suffix=secrets.token_hex(6)
    a,_=google_login(client,monkeypatch,'a'+suffix,'a'+suffix+'@example.test');assert a.status_code==200,a.text
    aid=a.json()['user']['id'];ah=headers(a.json()['access_token'])
    assert client.put('/account/state',headers=ah,json={'patch':{'projects':[{'name':'Private fixture'}]}}).status_code==200
    a2,_=google_login(client,monkeypatch,'a'+suffix,'changed'+suffix+'@example.test');assert a2.json()['user']['id']==aid
    b,_=google_login(client,monkeypatch,'b'+suffix,'b'+suffix+'@example.test');bh=headers(b.json()['access_token'])
    assert b.json()['user']['id']!=aid
    assert client.get('/account/state',headers=bh).json()['state']=={}
    assert client.get('/account/state',headers=headers(a2.json()['access_token'])).json()['state']['projects']
    collision,_=google_login(client,monkeypatch,'c'+suffix,'a'+suffix+'@example.test');assert collision.status_code==409
    assert client.post('/auth/logout',headers=ah).status_code==200
    assert client.get('/account/state',headers=ah).status_code==401

def test_invalid_expired_and_replay_challenges(client,monkeypatch):
    r,data=google_login(client,monkeypatch,'invalid','invalid@example.test',invalid=True);assert r.status_code==401
    with SessionLocal() as db:
        challenge=db.get(GoogleChallenge,token_hash(data['state']));challenge.expires_at=datetime.now(timezone.utc)-timedelta(minutes=1);db.commit()
    assert client.post('/auth/google',json={'state':data['state'],'code':'mock'}).status_code==401
    r,data=google_login(client,monkeypatch,'replay'+secrets.token_hex(5),'replay'+secrets.token_hex(5)+'@example.test');assert r.status_code==200
    assert client.post('/auth/google',json={'state':data['state'],'code':'mock'}).status_code==401
    assert client.get('/account/state',headers=headers('not-a-session')).status_code==401

def test_explicit_legacy_link_keeps_same_user_and_saved_data(client,monkeypatch):
    legacy=fixture_session();h=headers(legacy['access_token']);client.put('/account/state',headers=h,json={'patch':{'savedJobs':[{'title':'Existing job'}]}})
    linked,_=google_login(client,monkeypatch,'linked'+secrets.token_hex(5),legacy['user']['email'],link=legacy['access_token'])
    assert linked.status_code==200,linked.text
    assert linked.json()['user']['id']==legacy['user']['id']
    assert client.get('/account/state',headers=headers(linked.json()['access_token'])).json()['state']['savedJobs'][0]['title']=='Existing job'

def prepare_demo(client,h):
    assert client.put('/opportunities/profile',headers=h,json={'name':'Fixture student','education':'BSc Computer Science','skills':['Python','SQL'],'projects':['Built a documented API'],'availability':'June 2027','confirmed':True}).status_code==200
    jobs=client.post('/opportunities/discover',headers=h,json={'source':'demo'}).json()['jobs'];assert len(jobs)==2
    out=client.post('/opportunities/prepare',headers=h,json={'job_key':'demo:'+jobs[0]['id']});assert out.status_code==200,out.text
    return out.json()

def test_approval_content_change_expiry_isolation_and_duplicate_execution(client):
    h=headers(fixture_session()['access_token']);foreign=headers(fixture_session()['access_token']);p=prepare_demo(client,h);selection={'applications':{p['id']:p['content_hash']}}
    assert client.post('/opportunities/execute',headers=h,json=selection).status_code==409
    assert client.post('/opportunities/approve',headers=foreign,json=selection).status_code==404
    assert client.post('/opportunities/approve',headers=h,json=selection).status_code==200
    changed=client.put('/opportunities/queue/'+p['id'],headers=h,json={'availability':'July 2027'}).json();assert changed['content_hash']!=p['content_hash']
    assert client.post('/opportunities/execute',headers=h,json=selection).status_code==409
    selection={'applications':{p['id']:changed['content_hash']}};assert client.post('/opportunities/approve',headers=h,json=selection).status_code==200
    with SessionLocal() as db:r=db.get(ApplicationPackage,p['id']);r.approved_until=datetime.now(timezone.utc)-timedelta(seconds=1);db.commit()
    assert client.post('/opportunities/execute',headers=h,json=selection).status_code==409
    assert client.post('/opportunities/approve',headers=h,json=selection).status_code==200
    one=client.post('/opportunities/execute',headers=h,json=selection);two=client.post('/opportunities/execute',headers=h,json=selection)
    assert one.status_code==two.status_code==200
    assert one.json()['applications'][0]['confirmation']==two.json()['applications'][0]['confirmation']
    with SessionLocal() as db:assert db.query(DemoReceipt).filter_by(package_id=p['id']).count()==1

def test_missing_input_and_manual_handoff_never_submitted(client):
    session=fixture_session();h=headers(session['access_token']);p=prepare_demo(client,h)
    client.put('/opportunities/queue/'+p['id'],headers=h,json={'availability':''})
    assert client.post('/opportunities/approve',headers=h,json={'applications':{p['id']:p['content_hash']}}).status_code==409
    with SessionLocal() as db:
        from backend.routers.opportunities import digest
        row=db.get(ApplicationPackage,p['id']);row.packet={**row.packet,'missing':[],'job':{**row.packet['job'],'mode':'handoff','url':'https://example.org/apply'}};row.content_hash=digest(row.packet);row.status='ready_for_review';value=row.content_hash;db.commit()
    selection={'applications':{p['id']:value}};assert client.post('/opportunities/approve',headers=h,json=selection).status_code==200
    result=client.post('/opportunities/execute',headers=h,json=selection).json()['applications'][0]
    assert result['status']=='manual_handoff' and result['confirmation'] is None

def test_learning_grading_owner_boundary_and_idempotence(client):
    from backend.routers.assessment import BANK
    h=headers(fixture_session()['access_token']);other=headers(fixture_session()['access_token'])
    lesson=client.post('/learning/start',headers=h,json={'skill':'Python','language':'Tamil'});assert lesson.status_code==200,lesson.text
    packet=lesson.json();assert all('correct' not in q for q in packet['questions'])
    answers=[q['correct'] for q in BANK.values() if q['skill']=='Python'];request={'attempt_id':packet['attempt_id'],'answers':answers}
    assert client.post('/learning/submit',headers=other,json=request).status_code==404
    result=client.post('/learning/submit',headers=h,json=request);assert result.json()['score']==100
    assert client.post('/learning/submit',headers=h,json={**request,'answers':[0]*len(answers)}).json()==result.json()

def test_real_signature_verifier_rejects_wrong_audience_expiry_and_tampering(monkeypatch):
    import json,time
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    from google.auth import jwt,crypt
    from google.auth.transport import requests
    from backend.routers.auth import verify_identity
    private=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    pem=private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
    public=private.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    signer=crypt.RSASigner.from_string(pem,key_id='fixture-key')
    class Certificates:
        status=200
        data=json.dumps({'fixture-key':public}).encode()
    monkeypatch.setattr(requests,'Request',lambda:lambda url,method='GET':Certificates())
    monkeypatch.setenv('GOOGLE_CLIENT_ID','fixture-client')
    claims={'iss':'https://accounts.google.com','aud':'fixture-client','sub':'fixture-sub','email':'fixture@example.test','email_verified':True,'iat':int(time.time()),'exp':int(time.time())+600}
    raw=jwt.encode(signer,claims).decode();assert verify_identity(raw)['sub']=='fixture-sub'
    for changes in [{'aud':'another-client'},{'exp':int(time.time())-10},{'iss':'https://attacker.example'},{'email_verified':False}]:
        with pytest.raises(HTTPException):verify_identity(jwt.encode(signer,{**claims,**changes}).decode())
    with pytest.raises(HTTPException):verify_identity(raw[:-8]+'tampered')

def test_private_github_selection_revocation_and_secret_isolation(client,monkeypatch):
    from cryptography.fernet import Fernet
    from backend.models.github_connection import GitHubConnection
    from backend.routers import private_github
    monkeypatch.setenv('INTEGRATION_ENCRYPTION_KEY',Fernet.generate_key().decode())
    session=fixture_session();uid=session['user']['id'];h=headers(session['access_token'])
    with SessionLocal() as db:db.add(GitHubConnection(user_id=uid,encrypted_token=private_github.cipher().encrypt(b'fixture-private-token').decode(),login='fixture',selected=[]));db.commit()
    revoked=[False]
    class Response:
        def __init__(self,data,status=200):self.data=data;self.status_code=status
        def json(self):return self.data
        def raise_for_status(self):assert self.status_code==200
    class GitHub:
        def __init__(self,**kwargs):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def get(self,url,**kwargs):
            if url.endswith('/user/installations'):return Response({'installations':[{'id':1}]},401 if revoked[0] else 200)
            if url.endswith('/repositories'):return Response({'repositories':[{'id':11,'full_name':'fixture/private','private':True,'pushed_at':'2026-10-23'}]})
            if url.endswith('/languages'):return Response({'Python':100})
            raise AssertionError('Unexpected private API read')
    monkeypatch.setattr(private_github.httpx,'Client',GitHub)
    available=client.get('/github/private/repositories',headers=h);assert available.status_code==200
    assert client.put('/github/private/selection',headers=h,json={'repository_ids':[99]}).status_code==403
    assert client.put('/github/private/selection',headers=h,json={'repository_ids':[11]}).status_code==200
    evidence=client.get('/github/private/evidence',headers=h).json();assert evidence['ai_transmission'] is False and evidence['repositories'][0]['languages']==['Python']
    assert 'fixture-private-token' not in str(client.get('/account/export',headers=h).json())
    assert 'encrypted_token' not in str(client.get('/account/export',headers=h).json())
    revoked[0]=True;assert client.get('/github/private/repositories',headers=h).status_code==409
    assert client.delete('/github/private/connection',headers=h).status_code==200
    with SessionLocal() as db:assert db.get(GitHubConnection,uid) is None

def test_scan_ocr_requires_local_engine_and_cleans_temporary_files(monkeypatch):
    from backend.services import resume_ocr
    monkeypatch.delenv('TESSERACT_PATH',raising=False);monkeypatch.setattr(resume_ocr.shutil,'which',lambda name:None)
    with pytest.raises(HTTPException) as error:resume_ocr.read_scanned_pdf(b'fixture')
    assert error.value.status_code==503

def test_demo_sessions_are_separate_and_do_not_require_google(client):
    a=client.post('/auth/demo');b=client.post('/auth/demo')
    assert a.status_code==b.status_code==200
    assert a.json()['user']['id']!=b.json()['user']['id']
    assert a.json()['user']['provider']=='demo'
    h=headers(a.json()['access_token']);other=headers(b.json()['access_token'])
    assert client.put('/account/state',headers=h,json={'patch':{'projects':[{'name':'Demo project'}]}}).status_code==200
    assert client.get('/account/state',headers=other).json()['state']=={}
