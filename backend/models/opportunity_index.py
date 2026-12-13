"""Shared public vacancy snapshots; no student evidence is stored here."""
from sqlalchemy import Column,String,JSON,DateTime,Boolean,Integer
from backend.db.database import Base
class OpportunitySource(Base):
    __tablename__='opportunity_sources'
    id=Column(String(160),primary_key=True)
    provider=Column(String(20),nullable=False)
    board=Column(String(100),nullable=False)
    next_due=Column(DateTime(timezone=True),nullable=False)
    last_success=Column(DateTime(timezone=True))
    failures=Column(Integer,nullable=False,default=0)
class IndexedOpportunity(Base):
    __tablename__='indexed_opportunities'
    key=Column(String(220),primary_key=True)
    source_id=Column(String(160),nullable=False,index=True)
    facts=Column(JSON,nullable=False)
    revision=Column(String(64),nullable=False)
    first_seen=Column(DateTime(timezone=True),nullable=False)
    last_checked=Column(DateTime(timezone=True),nullable=False)
    active=Column(Boolean,nullable=False,default=True)
