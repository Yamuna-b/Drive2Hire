"""Run with python -m backend.opportunity_worker. Configure reviewed boards server-side."""
import asyncio,hashlib,html,json,os,re
from datetime import datetime,timezone,timedelta
import httpx
from sqlalchemy import select
from backend.db.database import SessionLocal
from backend.models.opportunity_index import OpportunitySource,IndexedOpportunity

def now():return datetime.now(timezone.utc)
def apply_snapshot(db,source,jobs,checked):
    seen=set()
    for job in jobs:
        key=source.id+':'+str(job['id']);seen.add(key)
        revision=hashlib.sha256(json.dumps(job,sort_keys=True).encode()).hexdigest()
        row=db.get(IndexedOpportunity,key)
        if row is None:row=IndexedOpportunity(key=key,source_id=source.id,first_seen=checked);db.add(row)
        row.facts=job;row.revision=revision;row.last_checked=checked;row.active=True
    for row in db.query(IndexedOpportunity).filter_by(source_id=source.id,active=True):
        # Require a full successful snapshot and at least one hour before retirement.
        if row.key not in seen and (checked-row.last_checked.replace(tzinfo=timezone.utc)).total_seconds()>=3600:row.active=False
    source.last_success=checked;source.failures=0;source.next_due=checked+timedelta(minutes=30)
async def tick():
    if SessionLocal is None:raise RuntimeError('Configure DATABASE_URL first')
    from backend.services.public_job_sources import fetch_source
    specs=[]
    for provider,variable in [('greenhouse','OPPORTUNITY_GREENHOUSE_BOARDS'),('lever','OPPORTUNITY_LEVER_BOARDS')]:
        specs.extend((provider,b.strip()) for b in os.getenv(variable,'').split(',') if re.fullmatch(r'[A-Za-z0-9_-]{1,100}',b.strip()))
    with SessionLocal() as db:
        for provider,board in specs:
            key=provider+':'+board
            if db.get(OpportunitySource,key) is None:db.add(OpportunitySource(id=key,provider=provider,board=board,next_due=now(),failures=0))
        db.commit()
    for provider,board in specs:
        with SessionLocal() as db:
            source=db.execute(select(OpportunitySource).where(OpportunitySource.id==provider+':'+board,OpportunitySource.next_due<=now()).with_for_update(skip_locked=True)).scalar_one_or_none()
            if source is None:continue
            try:
                async with httpx.AsyncClient(timeout=15,follow_redirects=False) as client:
                    jobs=await asyncio.wait_for(fetch_source(client,provider,board),timeout=25)
                apply_snapshot(db,source,jobs,now())
            except (httpx.HTTPError,ValueError,KeyError,TypeError,TimeoutError):
                source.failures+=1;source.next_due=now()+timedelta(minutes=min(360,5*2**min(source.failures,6)))
            db.commit()
async def main():
    while True:
        try:await tick()
        except Exception:print('Opportunity worker unavailable; check database configuration and migrations.')
        await asyncio.sleep(60)
if __name__=='__main__':asyncio.run(main())
