from tests.test_acceptance import client,fixture_session,headers
from tests.test_google_and_queue import prepare_demo

def test_confirmed_selection_preserves_profile_and_invalidates_approval(client,monkeypatch):
    monkeypatch.setenv('ENABLE_DEMO_APPLICATIONS','true');h=headers(fixture_session()['access_token']);p=prepare_demo(client,h)
    original=client.get('/opportunities/profile',headers=h).json();old={'applications':{p['id']:p['content_hash']}}
    assert client.post('/opportunities/approve',headers=h,json=old).status_code==200
    path='/opportunities/queue/'+p['id']+'/resume/selection'
    response=client.put(path,headers=h,json={'profile_hash':original['profile_hash'],'skills':['SQL'],'project_indices':[]});assert response.status_code==200,response.text
    result=response.json();assert result['packet']['resume']['origin']=='confirmed_selection'
    assert 'SQL' in result['packet']['resume']['content']
    assert 'Python' not in result['packet']['resume']['content']
    assert result['packet']['generated_resume']==p['packet']['resume']
    assert client.get('/opportunities/profile',headers=h).json()==original
    assert client.post('/opportunities/execute',headers=h,json=old).status_code==409

def test_selection_rejects_new_claims_stale_profile_and_foreign_account(client,monkeypatch):
    monkeypatch.setenv('ENABLE_DEMO_APPLICATIONS','true');h=headers(fixture_session()['access_token']);foreign=headers(fixture_session()['access_token']);p=prepare_demo(client,h)
    profile=client.get('/opportunities/profile',headers=h).json();path='/opportunities/queue/'+p['id']+'/resume/selection';body={'profile_hash':profile['profile_hash'],'skills':['Python'],'project_indices':[0]}
    assert client.put(path,headers=foreign,json=body).status_code==404
    assert client.put(path,headers=h,json={**body,'skills':['Invented qualification']}).status_code==422
    assert client.put(path,headers=h,json={**body,'project_indices':[99]}).status_code==422
    assert client.put(path,headers=h,json={**body,'profile_hash':'0'*64}).status_code==409
