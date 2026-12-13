import asyncio
import pytest
from backend.services.public_job_sources import fetch_source

class Response:
    def __init__(self,value):self.value=value
    def raise_for_status(self):pass
    def json(self):return self.value

def posting(id):return {'id':str(id),'text':'Software Engineer','categories':{'location':'Bengaluru','commitment':'Full-time'},'descriptionPlain':'Build APIs','lists':[{'text':'Requirements','content':'Python SQL required'}],'applyUrl':'https://jobs.lever.co/fixture/'+str(id)}

def test_lever_pagination_and_requirements():
    class Client:
        async def get(self,url,params):return Response([posting(i) for i in range(100)] if params['skip']==0 else [posting(100)])
    jobs=asyncio.run(fetch_source(Client(),'lever','fixture'));assert len(jobs)==101
    assert 'Python SQL required' in jobs[0]['description']
    assert jobs[0]['source_posted_at'] is None
    assert jobs[0]['mode']=='handoff'

def test_repeated_page_is_not_complete_snapshot():
    class Client:
        async def get(self,url,params):return Response([posting(i) for i in range(100)])
    with pytest.raises(ValueError,match='Repeated page'):asyncio.run(fetch_source(Client(),'lever','fixture'))

def test_unsafe_destination_rejected():
    class Client:
        async def get(self,url,params):return Response([{**posting(1),'applyUrl':'http://example.test'}])
    with pytest.raises(ValueError,match='destination'):asyncio.run(fetch_source(Client(),'lever','fixture'))
