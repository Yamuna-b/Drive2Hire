"""Google OIDC code + PKCE, subject identities, and opaque local sessions."""
import os,secrets,hashlib,base64
from datetime import datetime,timedelta,timezone
from urllib.parse import urlencode
import httpx
from fastapi import APIRouter,HTTPException,Depends
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from backend.db.database import get_db
from backend.models.user import User
from backend.models.google_identity import GoogleIdentity,GoogleChallenge
from backend.models.auth_session import AuthSession
from backend.security import token_hash,current_user_id,bearer
router=APIRouter()
def audience():return os.getenv('GOOGLE_CLIENT_ID','')
def redirects():return [v.strip() for v in os.getenv('GOOGLE_REDIRECT_URIS','').split(',') if v.strip()]
def now():return datetime.now(timezone.utc)

@router.get('/health')
def health():
    return {'google_oauth':bool(audience() and os.getenv('GOOGLE_CLIENT_SECRET') and redirects()),'client_id':audience(),'redirect_uris':redirects(),'flow':'authorization code + PKCE; backend ID-token verification','legacy_accounts':'preserved; explicit linking requires an active legacy session'}

class Start(BaseModel):
    redirect_uri:str=Field(max_length=512)
    link_existing:bool=False

@router.post('/google/start')
def start(request:Start,credentials=Depends(bearer),db:Session=Depends(get_db)):
    if not audience() or not os.getenv('GOOGLE_CLIENT_SECRET'):raise HTTPException(503,'The developer must configure the Google Web OAuth client on the backend.')
    if request.redirect_uri not in redirects():raise HTTPException(400,'This extension redirect URL is not configured on the backend. Ask the developer to add the exact Chrome redirect URL.')
    link_id=None
    if request.link_existing:link_id=current_user_id(credentials,db)
    state=secrets.token_urlsafe(32);nonce=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(48)
    db.query(GoogleChallenge).filter(GoogleChallenge.expires_at<now()).delete()
    db.add(GoogleChallenge(state_hash=token_hash(state),nonce_hash=token_hash(nonce),verifier=verifier,redirect_uri=request.redirect_uri,link_user_id=link_id,expires_at=now()+timedelta(minutes=5)));db.commit()
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    return {'state':state,'authorization_url':'https://accounts.google.com/o/oauth2/v2/auth?'+urlencode({'client_id':audience(),'redirect_uri':request.redirect_uri,'response_type':'code','scope':'openid email profile','state':state,'nonce':nonce,'code_challenge':challenge,'code_challenge_method':'S256','prompt':'select_account'})}

def verify_identity(raw):
    from google.oauth2.id_token import verify_oauth2_token
    from google.auth.transport.requests import Request
    try:info=verify_oauth2_token(raw,Request(),audience=audience())
    except Exception:raise HTTPException(401,'Google identity token is invalid or expired.')
    if info.get('iss') not in ('accounts.google.com','https://accounts.google.com') or info.get('aud')!=audience() or not info.get('sub') or info.get('email_verified') is not True or not info.get('email'):
        raise HTTPException(401,'A verified Google identity for this application is required.')
    return info

class Complete(BaseModel):
    code:str=Field(min_length=1,max_length=4096)
    state:str=Field(min_length=20,max_length=128)

def exchange_code(code,challenge):
    try:
        with httpx.Client(timeout=15) as client:
            response=client.post('https://oauth2.googleapis.com/token',data={'code':code,'client_id':audience(),'client_secret':os.environ['GOOGLE_CLIENT_SECRET'],'redirect_uri':challenge.redirect_uri,'grant_type':'authorization_code','code_verifier':challenge.verifier})
            response.raise_for_status();return response.json()['id_token']
    except Exception:raise HTTPException(401,'Google sign-in could not be completed. Please start again.')

@router.post('/google')
def complete(request:Complete,db:Session=Depends(get_db)):
    challenge=db.query(GoogleChallenge).filter_by(state_hash=token_hash(request.state)).with_for_update().first()
    if not challenge or challenge.expires_at.replace(tzinfo=timezone.utc)<=now():raise HTTPException(401,'Sign-in request is invalid or expired. Please start again.')
    info=verify_identity(exchange_code(request.code,challenge))
    if not secrets.compare_digest(token_hash(str(info.get('nonce',''))),challenge.nonce_hash):raise HTTPException(401,'Google sign-in nonce mismatch.')
    identity=db.get(GoogleIdentity,info['sub'])
    if challenge.link_user_id and identity and identity.user_id!=challenge.link_user_id:raise HTTPException(409,'This Google identity already has another Drive2Hire account. Accounts have not been merged.')
    if identity:user=db.get(User,identity.user_id)
    elif challenge.link_user_id:
        user=db.get(User,challenge.link_user_id)
        if db.query(GoogleIdentity).filter_by(user_id=user.id).first():raise HTTPException(409,'This account is already linked to another Google identity.')
        collision=db.query(User).filter_by(email=info['email'].lower()).first()
        if collision and collision.id!=user.id:raise HTTPException(409,'Another preserved account uses this Google email. A reviewed migration is required; no data was merged.')
        user.email=info['email'].lower()
        db.add(GoogleIdentity(subject=info['sub'],user_id=user.id))
    else:
        if db.query(User).filter_by(email=info['email'].lower()).first():raise HTTPException(409,'An existing account uses this email. Its data is preserved. Link Google from an active legacy session, or ask the developer for a reviewed migration. No automatic merge occurred.')
        user=User(name=info.get('name') or 'Student',email=info['email'].lower());db.add(user);db.flush();db.add(GoogleIdentity(subject=info['sub'],user_id=user.id))
    if challenge.link_user_id:db.query(AuthSession).filter_by(user_id=user.id).delete()
    raw=secrets.token_urlsafe(32);expires=now()+timedelta(hours=8)
    db.add(AuthSession(token_hash=token_hash(raw),user_id=user.id,expires_at=expires));db.delete(challenge)
    try:db.commit()
    except IntegrityError:db.rollback();raise HTTPException(409,'Sign-in changed in another window. Please try again.')
    return {'ok':True,'access_token':raw,'token_type':'bearer','expires_at':expires.isoformat(),'user':{'id':user.id,'name':info.get('name') or user.name,'email':user.email,'picture':info.get('picture',''),'google_id':info['sub'],'provider':'google','email_verified':True}}

@router.post('/logout')
def logout(user_id:int=Depends(current_user_id),credentials=Depends(bearer),db:Session=Depends(get_db)):
    db.query(AuthSession).filter_by(token_hash=token_hash(credentials.credentials),user_id=user_id).delete();db.commit();return {'ok':True}

@router.post('/register')
@router.post('/login')
@router.post('/guest')
@router.post('/password')
def retired():raise HTTPException(410,'Drive2Hire now uses Continue with Google. Existing account data has been preserved.')

@router.post('/demo')
def demo(db:Session=Depends(get_db)):
    """Isolated anonymous review workspace. Never attach by a supplied name/email."""
    user=User(name='Local Demo',email='demo-'+secrets.token_hex(16)+'@guest.invalid')
    db.add(user);db.flush();raw=secrets.token_urlsafe(32);expires=now()+timedelta(days=7)
    db.add(AuthSession(token_hash=token_hash(raw),user_id=user.id,expires_at=expires));db.commit()
    return {'ok':True,'access_token':raw,'expires_at':expires.isoformat(),'user':{'id':user.id,'name':user.name,'email':user.email,'provider':'demo'}}
