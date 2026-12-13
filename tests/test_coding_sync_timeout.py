import asyncio
from backend.services import platform_sync

def test_platform_deadline_returns_partial_results(monkeypatch):
    async def slow(handle):await asyncio.sleep(1)
    async def good(handle):return {'ok':True,'total_solved':4}
    monkeypatch.setattr(platform_sync,'fetch_leetcode',slow)
    monkeypatch.setattr(platform_sync,'fetch_codeforces',good)
    real_wait=asyncio.wait_for
    async def short_wait(coro,timeout):return await real_wait(coro,timeout=0.01)
    monkeypatch.setattr(asyncio,'wait_for',short_wait)
    import time
    started=time.monotonic()
    result=asyncio.run(platform_sync.sync_handles({'leetcode':'slow','codeforces':'fast'}))
    assert time.monotonic()-started<0.5
    assert result['ok']
    assert not result['stats']['leetcode']['ok']
    assert result['stats']['codeforces']['total_solved']==4
