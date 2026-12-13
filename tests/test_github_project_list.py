"""Synthetic API fixture: pagination must populate project choices beyond enrichment sample."""
import asyncio
from backend.services import github_evidence

def test_all_public_repo_metadata_including_forks_is_returned(monkeypatch):
    repos=[{'name':f'project-{i}','html_url':f'https://github.com/fixture/project-{i}','language':'Python','fork':i==6,'owner':{'login':'fixture'},'pushed_at':'2026-10-01'} for i in range(7)]
    class Response:
        status_code=200
        def __init__(self,data,next_page=False):self.data=data;self.links={'next':{'url':'fixture'}} if next_page else {}
        def json(self):return self.data
    class Client:
        def __init__(self,**kw):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def get(self,url,**kw):
            if url.endswith('/repos'):
                page=kw['params'].get('page',1)
                return Response(repos[:5],True) if page==1 else Response(repos[5:])
            if url.endswith('/languages'):return Response({'Python':10})
            if url.endswith('/contents') or url.endswith('/events/public'):return Response([])
            raise AssertionError(url)
    monkeypatch.setattr(github_evidence.httpx,'AsyncClient',Client)
    result=asyncio.run(github_evidence.collect('fixture'))
    assert len(result['top_repos'])==7
    assert result['top_repos'][-1]['fork'] is True
    assert result['top_repos'][-1]['evidence_eligible'] is False
    assert result['truncated'] is False
