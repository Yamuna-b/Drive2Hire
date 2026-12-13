"""GitHub App user authorization; selected read-only evidence, never forwarded to AI."""
import os,secrets
from datetime import datetime,timedelta,timezone
from urllib.parse import urlencode
import httpx
from cryptography.fernet import Fernet,InvalidToken
from fastapi import APIRouter,Depends,HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.models.github_connection import GitHubConnection,GitHubChallenge
from backend.security import current_user_id,token_hash
from backend.routers.auth import redirects
router=APIRouter()
def cipher():
    try:return Fernet(os.environ['INTEGRATION_ENCRYPTION_KEY'].encode())
    except (KeyError,ValueError):raise HTTPException(503,'Private GitHub connection is not configured.')
class Start(BaseModel):redirect_uri:str=Field(max_length=512)
@router.post('/start')
def start(request:Start,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    cipher()
    if not all(os.getenv(k) for k in ['GITHUB_APP_CLIENT_ID','GITHUB_APP_CLIENT_SECRET','GITHUB_APP_CALLBACK_URL']):raise HTTPException(503,'The developer must configure the read-only GitHub App first.')
    if request.redirect_uri not in redirects():raise HTTPException(400,'Extension redirect URL is not allowed.')
    state=secrets.token_urlsafe(32);db.add(GitHubChallenge(state_hash=token_hash(state),user_id=user_id,redirect_uri=request.redirect_uri,expires_at=datetime.now(timezone.utc)+timedelta(minutes=5)));db.commit()
    return {'authorization_url':'https://github.com/login/oauth/authorize?'+urlencode({'client_id':os.environ['GITHUB_APP_CLIENT_ID'],'redirect_uri':os.environ['GITHUB_APP_CALLBACK_URL'],'state':state})}
@router.get('/callback')
def callback(code:str,state:str,db:Session=Depends(get_db)):
    row=db.query(GitHubChallenge).filter_by(state_hash=token_hash(state)).with_for_update().first()
    if not row or row.expires_at.replace(tzinfo=timezone.utc)<=datetime.now(timezone.utc):raise HTTPException(401,'GitHub connection request expired.')
    try:
        with httpx.Client(timeout=15) as client:
            response=client.post('https://github.com/login/oauth/access_token',headers={'Accept':'application/json'},data={'client_id':os.environ['GITHUB_APP_CLIENT_ID'],'client_secret':os.environ['GITHUB_APP_CLIENT_SECRET'],'code':code,'redirect_uri':os.environ['GITHUB_APP_CALLBACK_URL']});response.raise_for_status();token=response.json()['access_token']
            me=client.get('https://api.github.com/user',headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json'});me.raise_for_status();login=me.json()['login']
    except Exception:raise HTTPException(401,'GitHub authorization failed. Please connect again.')
    # Replacement drops all selected evidence. Raw tokens are never returned to the browser.
    connection=db.get(GitHubConnection,row.user_id)
    if connection is None:connection=GitHubConnection(user_id=row.user_id);db.add(connection)
    connection.encrypted_token=cipher().encrypt(token.encode()).decode();connection.login=login;connection.selected=[]
    redirect=row.redirect_uri;db.delete(row);db.commit();return RedirectResponse(redirect+'?github=connected',status_code=302)
def token_for(user_id,db):
    row=db.get(GitHubConnection,user_id)
    if not row:raise HTTPException(409,'Connect GitHub to use private evidence.')
    try:return row,cipher().decrypt(row.encrypted_token.encode()).decode()
    except InvalidToken:raise HTTPException(409,'Reconnect GitHub; the stored connection cannot be read.')
def fetch_repositories(user_id,db):
    row,token=token_for(user_id,db)
    with httpx.Client(timeout=15,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json'}) as client:
        installs=client.get('https://api.github.com/user/installations',params={'per_page':100})
        if installs.status_code in (401,403):raise HTTPException(409,'GitHub access expired or was revoked. Reconnect; unavailable evidence is not a missing skill.')
        installs.raise_for_status();repos=[]
        for install in installs.json().get('installations',[])[:10]:
            for page in range(1,6):
                response=client.get(f'https://api.github.com/user/installations/{int(install["id"])}/repositories',params={'per_page':100,'page':page})
                if response.status_code!=200:break
                batch=response.json().get('repositories',[]);repos.extend(batch)
                if len(batch)<100:break
    return row,token,{r['id']:r for r in repos}
@router.get('/repositories')
def repositories(user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row,_,repos=fetch_repositories(user_id,db)
    return {'login':row.login,'repositories':[{'id':id,'name':r['full_name'],'private':r['private'],'selected':id in row.selected} for id,r in repos.items()],'scope':'Repositories available to this user through the GitHub App; up to 500 per installation.'}
class Selection(BaseModel):repository_ids:list[int]=Field(max_length=20)
@router.put('/selection')
def selection(request:Selection,user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row,_,repos=fetch_repositories(user_id,db)
    if any(id not in repos for id in request.repository_ids):raise HTTPException(403,'One of these repositories is no longer authorized.')
    row.selected=list(dict.fromkeys(request.repository_ids));db.commit();return {'ok':True}
@router.get('/evidence')
def evidence(user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row,token,repos=fetch_repositories(user_id,db);items=[]
    with httpx.Client(timeout=15,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json'}) as client:
        for id in row.selected:
            repo=repos.get(id)
            if not repo:continue
            response=client.get(f'https://api.github.com/repositories/{id}/languages')
            if response.status_code!=200:continue
            items.append({'name':repo['full_name'],'languages':list(response.json()),'pushed_at':repo.get('pushed_at'),'private':repo['private']})
    return {'repositories':items,'unavailable_count':len(row.selected)-len(items),'ai_transmission':False}
@router.delete('/connection')
def disconnect(user_id:int=Depends(current_user_id),db:Session=Depends(get_db)):
    row=db.get(GitHubConnection,user_id)
    if row:db.delete(row)
    db.query(GitHubChallenge).filter_by(user_id=user_id).delete();db.commit()
    return {'ok':True,'message':'Local connection and selected private evidence deleted. Revoke/uninstall the app in GitHub Settings to remove its upstream authorization.'}
