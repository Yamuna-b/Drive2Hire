from sqlalchemy import Column, Integer, String, ForeignKey
from backend.db.database import Base

class PasswordCredential(Base):
    __tablename__ = "password_credentials"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    password_hash = Column(String(512), nullable=False)
