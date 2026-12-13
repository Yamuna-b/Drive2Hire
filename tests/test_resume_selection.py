from tests.test_acceptance import client,fixture_session,headers,SessionLocal
from tests.test_google_and_queue import prepare_demo
from backend.models.application_package import ApplicationPackage
import base64,hashlib

def test_own_resume_isolation_exact_bytes_and_reapproval(client,monkeypatch):
    monkeypatch.setenv('ENABLE_DEMO_APPLICATIONS','true')
    h=headers(fixture_session()['access_token']);foreign=headers(fixture_session()['access_token']);p=prepare_demo(client,h)
    selection={'applications':{p['id']:p['content_hash']}}
    assert client.post('/opportunities/approve',headers=h,json=selection).status_code==200
    raw=b'Fixture student\nEducation: Computer Science\nSkills: Python and SQL\nProject: Documented API'
    path='/opportunities/queue/'+p['id']+'/resume'
    assert client.put(path,headers=foreign,files={'file':('resume.txt',raw,'text/plain')}).status_code==404
    response=client.put(path,headers=h,files={'file':('resume.txt',raw,'text/plain')});assert response.status_code==200,response.text
    changed=response.json();document=changed['packet']['resume']
    assert base64.b64decode(document['bytes_base64'])==raw
    assert document['sha256']==hashlib.sha256(raw).hexdigest()
    assert changed['packet']['generated_resume']==p['packet']['resume']
    assert changed['status']=='ready_for_review' and changed['content_hash']!=p['content_hash']
    assert client.post('/opportunities/execute',headers=h,json=selection).status_code==409
    with SessionLocal() as db:assert db.get(ApplicationPackage,p['id']).approved_hash is None
    assert client.put(path,headers=h,files={'file':('resume.pdf',b'Not a PDF','application/pdf')}).status_code==422
    restored=client.post(path+'/generated',headers=h);assert restored.status_code==200
    assert restored.json()['packet']['resume']==p['packet']['resume']
    assert restored.json()['status']=='ready_for_review'

def test_attachment_cannot_change_after_submission(client,monkeypatch):
    monkeypatch.setenv('ENABLE_DEMO_APPLICATIONS','true');h=headers(fixture_session()['access_token']);p=prepare_demo(client,h);selection={'applications':{p['id']:p['content_hash']}}
    assert client.post('/opportunities/approve',headers=h,json=selection).status_code==200
    assert client.post('/opportunities/execute',headers=h,json=selection).status_code==200
    assert client.put('/opportunities/queue/'+p['id']+'/resume',headers=h,files={'file':('resume.txt',b'Fixture','text/plain')}).status_code==409
