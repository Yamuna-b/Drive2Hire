from fastapi import APIRouter
from pydantic import BaseModel, Field
from backend.services.skill_taxonomy import resolve_many

router=APIRouter()

class Skills(BaseModel):
    skills: list[str] = Field(default_factory=list,max_length=40)

@router.post('/resolve')
def resolve(request: Skills):
    return {'concepts':resolve_many(request.skills),'attribution':'European Commission ESCO','scope':'Terminology alignment, not candidate proficiency validation.'}
