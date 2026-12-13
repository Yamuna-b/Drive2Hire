"""Export and delete all records owned by the authenticated account."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.db.database import Base, get_db
from backend.security import current_user_id
from backend.models.user_state import UserState
from backend.models.user import User
from pydantic import BaseModel, Field
from fastapi import HTTPException
import json

router = APIRouter()

STATE_FIELDS = {"userSkills", "savedJobs", "applications", "codingHandles", "codingStats",
                "codingSessions", "actionPlanTasks", "projects", "proficiencyAnswers",
                "socraticAnswers", "assessmentAnswers", "language", "candidatePreferences", "jobInterviews", "githubHandle", "githubRepos", "githubActivity"}

class StatePatch(BaseModel):
    patch: dict = Field(default_factory=dict)

@router.get("/state")
def get_state(user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    row = db.get(UserState, user_id)
    return {"state": row.data if row else {}, "version": row.version if row else 0}

@router.put("/state")
def save_state(request: StatePatch, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    if set(request.patch) - STATE_FIELDS:
        raise HTTPException(422, "Unsupported state fields; resume text and session tokens stay on this device")
    if len(json.dumps(request.patch).encode()) > 512 * 1024:
        raise HTTPException(413, "Saved state is too large")
    # Lock the always-present owner row, including the initial state creation.
    db.query(User).filter_by(id=user_id).with_for_update().one()
    row = db.query(UserState).filter_by(user_id=user_id).first()
    if row is None:
        row = UserState(user_id=user_id, data={}, version=0)
        db.add(row)
    row.data = {**row.data, **request.patch}
    row.version += 1
    db.commit()
    return {"ok": True, "version": row.version}

@router.get("/export")
def export_account(user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    records = {}
    for table in Base.metadata.sorted_tables:
        if "user_id" in table.c and table.name not in {"auth_sessions", "password_credentials", "github_connections", "github_challenges"}:
            rows = db.execute(table.select().where(table.c.user_id == user_id)).mappings()
            records[table.name] = [dict(row) for row in rows]
    users = Base.metadata.tables["users"]
    records["account"] = dict(db.execute(users.select().where(users.c.id == user_id)).mappings().one())
    return {"records": records, "note": "Browser-local profile and resume data must be exported separately in the extension."}

@router.delete("/me")
def delete_account(user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    from backend.models.google_identity import GoogleChallenge
    db.query(GoogleChallenge).filter_by(link_user_id=user_id).delete()
    for table in reversed(Base.metadata.sorted_tables):
        if "user_id" in table.c:
            db.execute(table.delete().where(table.c.user_id == user_id))
    users = Base.metadata.tables["users"]
    db.execute(users.delete().where(users.c.id == user_id))
    db.commit()
    return {"ok": True, "note": "Server account deleted. Clear extension data on each device separately."}
