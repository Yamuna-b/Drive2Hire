from sqlalchemy import Column,Integer,String,JSON,ForeignKey,DateTime
from backend.db.database import Base
class ApplicationPackage(Base):
    __tablename__='application_packages'
    id=Column(String(64),primary_key=True)
    user_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True)
    packet=Column(JSON,nullable=False)
    content_hash=Column(String(64),nullable=False)
    status=Column(String(32),nullable=False)
    approved_hash=Column(String(64),nullable=True)
    approved_until=Column(DateTime(timezone=True),nullable=True)
    confirmation=Column(JSON,nullable=True)
class DemoReceipt(Base):
    __tablename__='demo_receipts'
    package_id=Column(String(64),ForeignKey('application_packages.id'),primary_key=True)
    user_id=Column(Integer,ForeignKey('users.id'),nullable=False)
    confirmation_id=Column(String(64),nullable=False)
    content_hash=Column(String(64),nullable=False)

class EmployerSubmission(Base):
    """Durable duplicate guard, including uncertain outcomes, across package revisions."""
    __tablename__='employer_submissions'
    key=Column(String(64),primary_key=True)
    package_id=Column(String(64),ForeignKey('application_packages.id'),nullable=False)
