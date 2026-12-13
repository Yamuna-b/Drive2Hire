"""Account-owned, source-backed coding progress and placement targets."""
from collections import Counter
from datetime import datetime, timezone, timedelta
import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.security import current_user_id
from backend.models.user import User
from backend.models.user_state import UserState
from backend.models.coding_session import CodingSession
from backend.services.platform_sync import sync_handles

router=APIRouter()
TOPICS=['Arrays','Strings','Hashing','Trees','Graphs','Dynamic Programming','Linked Lists','Sorting','Binary Search','Greedy','Stacks','Queues','Math']
ALIASES={'array':'Arrays','arrays':'Arrays','string':'Strings','strings':'Strings','hash table':'Hashing','hashing':'Hashing','tree':'Trees','trees':'Trees','binary tree':'Trees','graph':'Graphs','graphs':'Graphs','dfs and similar':'Graphs','dp':'Dynamic Programming','dynamic programming':'Dynamic Programming','linked list':'Linked Lists','linked lists':'Linked Lists','sortings':'Sorting','sorting':'Sorting','binary search':'Binary Search','greedy':'Greedy','stack':'Stacks','stacks':'Stacks','queue':'Queues','queues':'Queues','math':'Math','mathematics':'Math'}
def topic(value):return ALIASES.get(str(value).strip().lower(),str(value).strip().title())
def locked_state(db,uid):
    db.query(User).filter_by(id=uid).with_for_update().one()
    row=db.get(UserState,uid)
    if not row:row=UserState(user_id=uid,data={},version=0);db.add(row)
    return row

def build_dashboard(state,job_topics=None,now=None):
    now=now or datetime.now(timezone.utc)
    progress=state.get('codingProgress') or {};problems=progress.get('problems',[]);observations=progress.get('observations',{})
    goal=state.get('placementGoal') or {};target=max(1,int(goal.get('target_count',10)))
    by_topic={};difficulty=Counter();days=set();platforms=state.get('codingStats') or {}
    for p in problems:
        difficulty[p.get('difficulty') or 'Unknown']+=1
        if p.get('accepted_at'):days.add(p['accepted_at'][:10])
        for t in set(topic(t) for t in p.get('topics',[])):
            counts=by_topic.setdefault(t,Counter());counts[p.get('difficulty') or 'Unknown']+=1
    # Account-wide topic counts are preferred to a bounded recent-submission sample.
    account_topics={}
    for source in platforms.values():
        if not source.get('ok'):continue
        for name,count in (source.get('topics') or {}).items():
            if isinstance(count,(int,float)) and count>0:account_topics[topic(name)]=account_topics.get(topic(name),0)+int(count)
    wanted=[topic(t) for t in goal.get('topics',[])];required=[topic(t) for t in job_topics or []]
    names=list(dict.fromkeys(TOPICS+wanted+required+list(account_topics)+list(by_topic)))
    matrix=[]
    for name in names:
        count=account_topics.get(name,sum(by_topic.get(name,{}).values()))
        matrix.append({'topic':name,'count':count,'target':target,'coverage_percent':min(100,round(count/target*100)),'difficulty':dict(by_topic.get(name,{})),'status':'untouched' if count==0 else ('target_met' if count>=target else 'practising'),'required_for_job':name in required,'goal_topic':name in wanted})
    ranked=sorted((r for r in matrix if r['count']>0),key=lambda r:(-r['coverage_percent'],r['topic']))
    cursor=now.date()
    if cursor.isoformat() not in days:cursor-=timedelta(days=1)
    streak=0
    while cursor.isoformat() in days:streak+=1;cursor-=timedelta(days=1)
    measured=[p['observed_minutes'] for p in problems if p.get('observed_minutes') is not None]
    observed_seconds=sum(o.get('visible_seconds',0) for o in observations.values())
    sessions=progress.get('sessions',[])
    public_totals={k:v.get('total_solved') for k,v in platforms.items() if v.get('ok') and v.get('total_solved') is not None}
    return {'goal':goal,'matrix':matrix,'strongest':ranked[:3],'weakest':sorted(ranked,key=lambda r:(r['coverage_percent'],r['topic']))[:3],'untouched':[r['topic'] for r in matrix if r['count']==0], 'problems':sorted(problems,key=lambda p:p.get('accepted_at',''),reverse=True)[:100], 'sessions':sessions[-60:][::-1],'public_totals':public_totals,'imported_solved':len(problems),'difficulty':dict(difficulty),'visible_minutes':round(observed_seconds/60,1),'average_observed_minutes':round(sum(measured)/len(measured),1) if measured else None,'streak':streak,'streak_scope':'Consecutive accepted days within imported public submission history; may be a lower bound','coverage_scope':f'Practice coverage = accepted problem count / chosen target of {target}, capped at 100%. This is not a proficiency score. Difficulty cells use imported submissions; totals may cover a larger public sample.','required_topics':required,'last_sync':progress.get('last_sync'),'source_errors':{k:v.get('error') or v.get('activity_error') for k,v in platforms.items() if not v.get('ok') or v.get('activity_error')}}

class Goal(BaseModel):
    company:str=Field(default='',max_length=200)
    role:str=Field(default='',max_length=200)
    topics:list[str]=Field(default_factory=list,max_length=30)
    target_count:int=Field(default=10,ge=1,le=1000)

@router.put('/goal')
def save_goal(request:Goal,uid:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=locked_state(db,uid);row.data={**row.data,'placementGoal':request.model_dump()};row.version+=1;db.commit();return {'ok':True,'goal':request.model_dump()}

@router.get('/dashboard')
def dashboard(job_topics:str='',uid:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=db.get(UserState,uid);return build_dashboard(row.data if row else {},job_topics.split(',') if job_topics else [])

class Observation(BaseModel):
    session_id:str=Field(min_length=1,max_length=120)
    platform:str=Field(pattern='^(leetcode|codeforces|gfg|hackerrank)$')
    problem_id:str=Field(max_length=250)
    title:str=Field(max_length=300)
    visible_seconds:int=Field(ge=0,le=86400)
    job_url:str=Field(default='',max_length=2000)

@router.post('/observe')
def observe(request:Observation,uid:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=locked_state(db,uid);progress=dict(row.data.get('codingProgress') or {});observations=dict(progress.get('observations') or {});previous=observations.get(request.session_id,{})
    observations[request.session_id]={**request.model_dump(),'visible_seconds':max(request.visible_seconds,previous.get('visible_seconds',0)),'started_at':previous.get('started_at') or datetime.now(timezone.utc).isoformat(),'updated_at':datetime.now(timezone.utc).isoformat()}
    progress['observations']=dict(list(observations.items())[-500:]);row.data={**row.data,'codingProgress':progress};row.version+=1;db.commit();return {'ok':True,'observations':len(observations)}

class SyncRequest(BaseModel):
    handles:dict[str,str]|None=None

def normalize_problem(platform,item):
    timestamp=item.get('timestamp') or item.get('accepted_at_unix')
    if not timestamp:return None
    try:accepted=datetime.fromtimestamp(int(timestamp),timezone.utc)
    except (ValueError,TypeError,OverflowError):return None
    slug=item.get('titleSlug') or item.get('problem_id')
    if not slug:return None
    return {'platform':platform,'problem_id':slug,'name':item.get('title') or item.get('problem') or slug,'topics':[topic(t) for t in item.get('tags',[])],'difficulty':item.get('difficulty') or 'Unknown','rating':item.get('rating'),'accepted_at':accepted.isoformat(),'submission_id':str(item.get('id') or item.get('submission_id') or ''),'url':item.get('url') or (f'https://leetcode.com/problems/{slug}/' if platform=='leetcode' else ''),'source':f'{platform} public accepted-submission API','status':'accepted','observed_minutes':None}

def same_problem(platform, canonical, observed):
    from urllib.parse import urlsplit
    import re
    path=urlsplit(observed).path if '://' in observed else observed
    if platform=='leetcode':
        return path.strip('/') in {canonical,'problems/'+canonical}
    if platform=='codeforces':
        match=re.search(r'(?:/contest/(\d+)/problem/|/problemset/problem/(\d+)/)([A-Za-z0-9]+)(?:/|$)',path)
        return (f'{match.group(1) or match.group(2)}-{match.group(3)}'==canonical) if match else path.strip('/')==canonical
    return path.strip('/')==canonical

@router.post('/sync')
async def sync(request:SyncRequest,uid:int=Depends(current_user_id),db:Session=Depends(get_db)):
    existing=db.get(UserState,uid);handles=request.handles if request.handles is not None else (existing.data.get('codingHandles',{}) if existing else {})
    if not isinstance(handles,dict) or len(handles)>4:raise HTTPException(422,'Use at most four coding platform handles')
    result=await sync_handles(handles);db.expire_all();row=locked_state(db,uid);state=dict(row.data);progress=dict(state.get('codingProgress') or {});old=list(progress.get('problems') or []);by_key={f"{p['platform']}:{p['problem_id']}":p for p in old};new=[];observations=progress.get('observations') or {}
    for platform,source in result.get('stats',{}).items():
        if not source.get('ok'):continue
        for item in source.get('recent_activity',[]):
            p=normalize_problem(platform,item)
            if not p:continue
            key=f"{platform}:{p['problem_id']}"
            if key in by_key:continue
            matching=[o for o in observations.values() if o.get('platform')==platform and same_problem(platform,p['problem_id'],o.get('problem_id','')) and o.get('started_at','') <= p['accepted_at']]
            if matching:p['observed_minutes']=round(sum(o['visible_seconds'] for o in matching)/60,1);p['job_urls']=list({o.get('job_url') for o in matching if o.get('job_url')})
            else:p['job_urls']=[]
            by_key[key]=p;new.append(p)
    groups={}
    for p in new:groups.setdefault((p['platform'],p['accepted_at'][:10]),[]).append(p)
    sessions=list(progress.get('sessions') or [])
    for (platform,day),items in groups.items():
        duration=sum(p.get('observed_minutes') or 0 for p in items)
        record=CodingSession(user_id=uid,platform=platform,session_type='public_verified_import',session_date=datetime.fromisoformat(day),duration_minutes=round(duration),problems_count=len(items),problems_solved=len(items),problems_data=[{**p,'problem_name':p['name'],'topic':', '.join(p['topics']),'solved_date':p['accepted_at'],'solve_time_minutes':None} for p in items],notes='Imported public accepted submissions. Duration is measured visible-page time when available, not platform-reported solve time.')
        db.add(record);db.flush();sessions.append({'id':record.id,'platform':platform,'date':day,'solved':len(items),'difficulty':dict(Counter(p['difficulty'] for p in items)),'visible_minutes':round(duration,1),'job_urls':list({u for p in items for u in p['job_urls']})})
    progress.update(problems=sorted(by_key.values(),key=lambda p:p['accepted_at'])[-500:],sessions=sessions[-120:],last_sync=datetime.now(timezone.utc).isoformat());row.data={**state,'codingProgress':progress,'codingStats':result.get('stats',{}),'codingHandles':handles};row.version+=1;db.commit()
    return {'ok':result.get('ok',False),'imported':len(new),'stats':result.get('stats',{}),'dashboard':build_dashboard(row.data)}
