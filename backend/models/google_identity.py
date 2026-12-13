from sqlalchemy import Column,Integer,String,ForeignKey,DateTime
from backend.db.database import Base
class GoogleIdentity(Base):
    __tablename__='google_identities'
    subject=Column(String(255),primary_key=True)
    user_id=Column(Integer,ForeignKey('users.id'),unique=True,nullable=False)
class GoogleChallenge(Base):
    __tablename__='google_challenges'
    state_hash=Column(String(64),primary_key=True)
    nonce_hash=Column(String(64),nullable=False)
    verifier=Column(String(128),nullable=False)
    redirect_uri=Column(String(512),nullable=False)
    link_user_id=Column(Integer,ForeignKey('users.id'),nullable=True)
    expires_at=Column(DateTime(timezone=True),nullable=False)
