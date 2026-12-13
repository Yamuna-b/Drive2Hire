from sqlalchemy import Column, Integer, String, JSON, ForeignKey, DateTime
from backend.db.database import Base
class LearningAttempt(Base):
    __tablename__='learning_attempts'
    id=Column(String(64),primary_key=True)
    user_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True)
    skill=Column(String(100),nullable=False)
    content=Column(JSON,nullable=False)
    result=Column(JSON,nullable=True)
    created_at=Column(DateTime(timezone=True),nullable=False)
