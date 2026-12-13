from sqlalchemy import Column, Integer, ForeignKey, JSON
from backend.db.database import Base

class UserState(Base):
    __tablename__ = "user_state"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    data = Column(JSON, nullable=False, default=dict)
    version = Column(Integer, nullable=False, default=1)
