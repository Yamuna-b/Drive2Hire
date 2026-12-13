"""Small deterministic practice bank. Scores describe these items only."""
from fastapi import APIRouter
from pydantic import BaseModel, Field
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.models.user_state import UserState
from backend.models.user import User
from backend.security import current_user_id
from backend.services.jd_parser import normalize_skill
from datetime import datetime, timezone, timedelta
import secrets
import hashlib
import json
from backend.services.interview_language import Language, localize
router=APIRouter()
BANK={
 'python-mutable': {'skill':'Python','question':'Why should a Python function avoid a mutable list as a default argument?','options':['The same list can be reused across calls','Lists cannot be passed to functions','Lists are always immutable'],'correct':0,'explanation':'Default arguments are evaluated once at function definition. Use None and create a new list inside the function.'},
 'sql-parameter': {'skill':'SQL','question':'How should untrusted values be included in a SQL query?','options':['Concatenate the input','Use bound parameters','Remove spaces from the input'],'correct':1,'explanation':'Bound parameters keep values separate from SQL syntax. Do not concatenate untrusted input.'},
 'git-merge': {'skill':'Git','question':'What is the purpose of a merge conflict resolution?','options':['Erase both branches','Choose and reconcile competing changes before committing','Automatically discard remote commits'],'correct':1,'explanation':'Inspect competing changes, reconcile the intended result, stage it and complete the merge.'},
 'api-idempotent': {'skill':'RESTful APIs','question':'What does an idempotent operation guarantee?','options':['Every response is identical','Repeating a request has the same intended effect as making it once','It never returns an error'],'correct':1,'explanation':'Idempotence concerns the intended server-side effect, not identical response bodies or status codes.'},
 'docker-image': {'skill':'Docker','question':'How does a container differ from an image?','options':['A container is a running or stopped instance created from an image','An image is a running process','They are identical concepts'],'correct':0,'explanation':'An image is a packaged filesystem and configuration; a container instantiates it with runtime state.'},
 'javascript-async': {'skill':'JavaScript','question':'What does awaiting a Promise do in an async function?','options':['Block all browser threads','Pause that function until the Promise settles','Convert every rejection into success'],'correct':1,'explanation':'Await suspends the async function. Rejections throw and can be handled with try/catch.'}
}
@router.get('/assessment')
def questions(language: Language = 'English'):
    return {'questions':[{'id':key,**{k:v for k,v in localize(key,item,language).items() if k not in {'correct','explanation'}}} for key,item in BANK.items()], 'language':language,'scope':'Practice on the returned items only; not a validated proficiency certification.'}
class Submission(BaseModel):
    answers: dict[str,int]=Field(default_factory=dict)
    language: Language = 'English'
@router.post('/assessment/grade')
def grade(request:Submission):
    results=[]
    for key,answer in request.answers.items():
        if key not in BANK:continue
        item=localize(key,BANK[key],request.language)
        results.append({'id':key,'skill':item['skill'],'correct':answer==item['correct'],'explanation':item['explanation']})
    correct=sum(r['correct'] for r in results)
    return {'results':results,'correct':correct,'attempted':len(results),'score':round(correct/len(results)*100) if results else None,'scope':'Practice item score only; not an overall competency rating.'}

class InterviewStart(BaseModel):
    skills: list[str] = Field(default_factory=list, max_length=100)
    language: Language = 'English'
    attempt_id: str | None = Field(default=None,max_length=100)
    review: bool = False

class InterviewGrade(BaseModel):
    attempt_id: str = Field(max_length=100)
    answers: dict[str,int] = Field(default_factory=dict,max_length=100)
    other_answers: dict[str,str] = Field(default_factory=dict,max_length=100)
    experience: dict = Field(default_factory=dict,max_length=100)
    example: str | None = Field(default=None,max_length=3000)
    preferences: dict[str,str] = Field(default_factory=dict,max_length=3)

def revision(key):
    return hashlib.sha256(json.dumps(BANK[key],sort_keys=True).encode()).hexdigest()[:16]


def account_memory(data):
    memory=dict(data.get('interviewMemory',{}))
    saved=dict(memory.get('questions',{}))
    # Recover previously completed checks without inventing their missing choices.
    for attempt in data.get('technicalInterviews',{}).values():
        for item in attempt.get('result',{}).get('results',[]):
            key=item.get('id')
            if key in BANK and key not in saved:
                saved[key]={'answer':None,'other_answer':'','correct':item['correct'],'revision':revision(key)}
    experience=dict(memory.get('experience',{}))
    example=memory.get('example','')
    for old in sorted(data.get('jobInterviews',{}).values(),key=lambda r:r.get('answeredAt',''),reverse=True):
        for name,value in old.get('experience',{}).items():experience.setdefault(name,value)
        if not example:example=old.get('answers',{}).get('Experience example','')
    return {**memory,'questions':saved,'experience':experience,'example':example}


@router.get('/interview/memory')
def read_memory(user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=db.get(UserState,user_id)
    memory=account_memory(row.data if row else {})
    skills=list(dict.fromkeys([BANK[k]['skill'] for k in memory['questions'] if k in BANK]+list(memory['experience'])))
    return {'memory':memory,'skills':skills}


@router.post('/interview/start')
def start_interview(request: InterviewStart, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    selected={normalize_skill(s).casefold() for s in request.skills}
    items=[key for key,item in BANK.items() if normalize_skill(item['skill']).casefold() in selected]
    db.query(User).filter_by(id=user_id).with_for_update().one()
    row=db.get(UserState,user_id)
    if row is None:
        row=UserState(user_id=user_id,data={},version=0);db.add(row)
    memory=account_memory(row.data)
    attempts=dict(row.data.get('technicalInterviews',{}))
    previous=attempts.get(request.attempt_id,{})
    reusable=previous.get('items')==items and 'result' not in previous and datetime.fromisoformat(previous['expires_at'])>datetime.now(timezone.utc)
    pending=previous.get('pending',items) if reusable else [key for key in items if request.review or memory['questions'].get(key,{}).get('revision')!=revision(key) or memory['questions'].get(key,{}).get('answer')==-3]
    attempt_id=request.attempt_id if reusable else secrets.token_urlsafe(24)
    attempts[attempt_id]={'items':items,'pending':pending,'language':request.language,'expires_at':previous['expires_at'] if reusable else (datetime.now(timezone.utc)+timedelta(hours=2)).isoformat()}
    row.data={**row.data,'interviewMemory':memory,'technicalInterviews':dict(list(attempts.items())[-20:])}
    row.version+=1;db.commit()
    covered={normalize_skill(BANK[key]['skill']) for key in items}
    return {'attempt_id':attempt_id,'questions':[{'id':key,**{k:v for k,v in localize(key,BANK[key],request.language).items() if k not in {'correct','explanation'}}} for key in pending],
            'saved_answers':{k:memory['questions'][k] for k in items if k in memory['questions']},'reused_count':len(items)-len(pending),
            'experience':memory['experience'],'example':memory['example'],'preferences':row.data.get('candidatePreferences',{}),
            'unassessed_skills':[s for s in request.skills if normalize_skill(s) not in covered], 'language':request.language}


@router.post('/interview/grade')
def grade_interview(request: InterviewGrade, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    db.query(User).filter_by(id=user_id).with_for_update().one()
    row=db.get(UserState,user_id)
    attempts=dict(row.data.get('technicalInterviews',{})) if row else {}
    attempt=attempts.get(request.attempt_id)
    if not attempt: raise HTTPException(404,'Interview not found')
    if 'result' in attempt: return attempt['result']
    if datetime.fromisoformat(attempt['expires_at'])<datetime.now(timezone.utc): raise HTTPException(410,'Interview expired; start again')
    pending=attempt.get('pending',attempt['items'])
    if set(request.answers)!=set(pending) or set(request.other_answers)-set(pending): raise HTTPException(422,'Answer every new question, or choose I do not know')
    memory=account_memory(row.data)
    for key in pending:
        item=BANK[key];answer=request.answers[key];other=request.other_answers.get(key,'').strip()
        if len(other)>3000 or answer < -3 or answer >= len(item['options']):raise HTTPException(422,'Invalid answer')
        if answer==-2 and not other:raise HTTPException(422,'Type your answer or choose an option')
        memory['questions'][key]={'answer':answer,'other_answer':other,'correct':None if answer in (-2,-3) else answer==item['correct'],'revision':revision(key),'updated_at':datetime.now(timezone.utc).isoformat()}
    # Experience remains an explicitly declared claim, separate from quiz scoring.
    from backend.routers.job import SkillExperience
    try:experience={normalize_skill(k):SkillExperience.model_validate(v).model_dump() for k,v in request.experience.items()}
    except ValueError:raise HTTPException(422,'Check your experience values')
    memory['experience']={**memory['experience'],**experience}
    if request.example is not None:memory['example']=request.example.strip()
    preferences=dict(row.data.get('candidatePreferences',{}))
    if request.preferences:
        if set(request.preferences)-{'roles','background','goals'} or any(len(v)>3000 for v in request.preferences.values()):raise HTTPException(422,'Check profile values')
        preferences.update(request.preferences);preferences['completedAt']=datetime.now(timezone.utc).isoformat()
    results=[]
    for key in attempt['items']:
        item=localize(key,BANK[key],attempt.get('language','English'));saved=memory['questions'].get(key)
        if saved is None:raise HTTPException(409,'Saved answers changed; reopen this check')
        results.append({'id':key,'skill':item['skill'],'question':item['question'],'correct':saved['correct'],'other_answer':saved.get('other_answer',''),'explanation':item['explanation']})
    graded=[r for r in results if r['correct'] is not None];correct=sum(r['correct'] for r in graded)
    result={'attempt_id':request.attempt_id,'language':attempt.get('language','English'),'results':results,'correct':correct,'attempted':len(graded),'saved_count':len(results),'score':round(100*correct/len(graded)) if graded else None,'completed_at':datetime.now(timezone.utc).isoformat(),'scope':'Choice-question score only; written answers are saved without automatic grading.'}
    attempts[request.attempt_id]={**attempt,'result':result}
    row.data={**row.data,'candidatePreferences':preferences,'interviewMemory':memory,'technicalInterviews':attempts};row.version+=1;db.commit()
    return result

from backend.services.interview_bank import EXTRA_ITEMS
BANK.update(EXTRA_ITEMS)
