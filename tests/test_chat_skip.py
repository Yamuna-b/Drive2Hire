from tests.test_acceptance import client,fixture_session,headers
from backend.main import _analysis_limits

def test_skip_is_ungraded_and_is_asked_again(client):
    _analysis_limits.buckets.clear();h=headers(fixture_session()['access_token'])
    started=client.post('/practice/interview/start',headers=h,json={'skills':['Python']}).json()
    ids=[q['id'] for q in started['questions']]
    graded=client.post('/practice/interview/grade',headers=h,json={'attempt_id':started['attempt_id'],'answers':{id:-3 for id in ids}})
    assert graded.status_code==200,graded.text
    assert graded.json()['score'] is None and graded.json()['attempted']==0
    assert all(row['correct'] is None for row in graded.json()['results'])
    next_job=client.post('/practice/interview/start',headers=h,json={'skills':['Python']}).json()
    assert {q['id'] for q in next_job['questions']}==set(ids)
