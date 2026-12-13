"""Optional model-assisted reflection; answers are self-reports, not verified competence."""
from fastapi import APIRouter
from pydantic import BaseModel, Field
from backend.services.gemini import generate_json, status, failure_reason
from backend.services.interview_language import Language
from backend.services.coach_language import local_coaching

router=APIRouter()
class CoachRequest(BaseModel):
    skills: list[str] = Field(default_factory=list, max_length=20)
    answers: dict[str,str] = Field(default_factory=dict)
    language: Language = 'English'
    use_llm: bool = False

@router.get("/provider")
def provider():
    return status()

@router.post("/coach")
def coach(request: CoachRequest):
    skills=[s[:100] for s in request.skills[:10]] or ["problem solving"]
    fallback={"questions":[f"Describe a project where you used {s}. What failed, how did you debug it, and what would you change?" for s in skills],"recommendations":[f"Build a small {s} project, add tests, and document a measurable outcome." for s in skills],"provider":"local_templates","fallback":True,"assessment":"Self-reported reflection; no validated proficiency score."}
    if request.answers:
        fallback["recommendations"] = [f"Review your {s} example: document the failing case, your debugging steps, the tradeoff you chose and a test or repository link. If you have not used {s}, build a small exercise first." for s in skills]
    fallback['questions'],fallback['recommendations']=local_coaching(skills,request.language,bool(request.answers))
    fallback['language']=request.language
    if not request.use_llm:return fallback
    schema={"type":"OBJECT","properties":{k:{"type":"ARRAY","items":{"type":"STRING"}} for k in ("questions","recommendations")},"required":["questions","recommendations"]}
    try:
        data=generate_json("Generate up to five concise Socratic technical questions and up to five actionable learning recommendations for the supplied skills and answers in the requested language. Ask about concrete reasoning, tradeoffs and debugging. Do not claim to verify competency or score English fluency.",request.model_dump(exclude={"use_llm"}),schema)
        if any(not isinstance(data.get(k),list) or not all(isinstance(x,str) and len(x)<3000 for x in data[k]) for k in ("questions","recommendations")):raise ValueError("Invalid response")
        return {**{k:data[k][:5] for k in ("questions","recommendations")},"language":request.language,"provider":getattr(data,"provider_model",None) or status()["model"],"requested_model":status()["model"],"fallback":False,"assessment":fallback["assessment"]}
    except Exception as error:
        return {**fallback,"reason":failure_reason(error)}
