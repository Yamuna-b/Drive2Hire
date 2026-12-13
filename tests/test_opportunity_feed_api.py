from tests.test_acceptance import client,fixture_session,headers,SessionLocal
from backend.models.opportunity_index import IndexedOpportunity
from datetime import datetime,timezone,timedelta
import secrets

def test_feed_isolation_dismissal_changes_and_stale_preparation(client):
    key='greenhouse:fixture:'+secrets.token_hex(6);now=datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add(IndexedOpportunity(key=key,source_id='greenhouse:fixture',revision='v1',first_seen=now,last_checked=now,active=True,facts={'id':key.split(':')[-1],'source':'greenhouse','title':'Python Intern','company':'Fixture','location':'Remote','description':'Python','url':'https://example.test/job','mode':'handoff'}));db.commit()
    token=fixture_session();other=fixture_session();h=headers(token['access_token']);b=headers(other['access_token'])
    profile={'name':'Fixture','education':'Student','skills':['Python'],'roles':'Python','availability':'Immediately','confirmed':True}
    assert client.put('/opportunities/profile',headers=h,json=profile).status_code==200
    feed=client.get('/opportunities/feed',headers=h);assert feed.status_code==200
    assert key in [j['key'] for j in feed.json()['jobs']]
    assert key not in [j['key'] for j in client.get('/opportunities/feed',headers=b).json()['jobs']]
    assert client.put('/opportunities/feed/'+key+'/decision',headers=h,json={'action':'dismissed'}).status_code==200
    assert key not in [j['key'] for j in client.get('/opportunities/feed',headers=h).json()['jobs']]
    with SessionLocal() as db:
        job=db.get(IndexedOpportunity,key);job.revision='v2';job.last_checked=now-timedelta(hours=3);db.commit()
    assert key in [j['key'] for j in client.get('/opportunities/feed',headers=h).json()['jobs']]
    assert client.post('/opportunities/prepare',headers=h,json={'job_key':key}).status_code==409
    with SessionLocal() as db:
        job=db.get(IndexedOpportunity,key);job.last_checked=now;db.commit()
    prepared=client.post('/opportunities/prepare',headers=h,json={'job_key':key});assert prepared.status_code==200
    packet=prepared.json();selection={'applications':{packet['id']:packet['content_hash']}}
    assert client.post('/opportunities/approve',headers=h,json=selection).status_code==200
    with SessionLocal() as db:
        job=db.get(IndexedOpportunity,key);job.revision='v3';db.commit()
    assert client.post('/opportunities/execute',headers=h,json=selection).status_code==409

def test_demo_jobs_disabled_in_normal_mode(client,monkeypatch):
    monkeypatch.delenv('ENABLE_DEMO_APPLICATIONS',raising=False)
    session=fixture_session();h=headers(session['access_token'])
    response=client.post('/opportunities/discover',headers=h,json={'source':'demo'})
    assert response.status_code==403
    assert all(item['packet']['job'].get('mode')!='demo' for item in client.get('/opportunities/queue',headers=h).json()['applications'])
