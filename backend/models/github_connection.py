from sqlalchemy import Column,Integer,String,JSON,DateTime,ForeignKey
from backend.db.database import Base
class GitHubConnection(Base):
    __tablename__='github_connections'
    user_id=Column(Integer,ForeignKey('users.id'),primary_key=True)
    encrypted_token=Column(String(8192),nullable=False)
    login=Column(String(100),nullable=False)
    selected=Column(JSON,nullable=False,default=list)
class GitHubChallenge(Base):
    __tablename__='github_challenges'
    state_hash=Column(String(64),primary_key=True)
    user_id=Column(Integer,ForeignKey('users.id'),nullable=False)
    redirect_uri=Column(String(512),nullable=False)
    expires_at=Column(DateTime(timezone=True),nullable=False)
