from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from io import BytesIO
from starlette.concurrency import run_in_threadpool

from backend.services.ats_checker import check_ats
from backend.services.jd_parser import _find_skills_in_text, _load_skills_config
from backend.services.resume_profile import organize_resume

router = APIRouter()


class SkillItem(BaseModel):
    name: str
    duration: Optional[str] = None


class ResumeCheckRequest(BaseModel):
    resume_text: str
    jd_text: Optional[str] = ""
    mandatory_skills: Optional[List[SkillItem]] = []
    nice_to_have_skills: Optional[List[SkillItem]] = []


def _text_from_upload(filename: str, data: bytes) -> str:
    name = (filename or "").lower()
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise HTTPException(status_code=500, detail="pypdf is not installed. pip install pypdf") from exc
        reader = PdfReader(BytesIO(data))
        if len(reader.pages) > 30:
            raise HTTPException(413, "Resume must have no more than 30 pages")
        pages = [page.extract_text() or "" for page in reader.pages]
        if sum(len(p.strip()) for p in pages)<40:
            from backend.services.resume_ocr import read_scanned_pdf
            return read_scanned_pdf(data)
        return "\n".join(pages)
    if name.endswith(".docx"):
        try:
            import zipfile
            import xml.etree.ElementTree as ET
        except ImportError as exc:
            raise HTTPException(status_code=400, detail="Cannot read this file type") from exc
        with zipfile.ZipFile(BytesIO(data)) as zf:
            if sum(i.file_size for i in zf.infolist()) > 20 * 1024 * 1024:
                raise HTTPException(413, "Expanded DOCX is too large")
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        texts = [node.text or "" for node in root.iter() if node.text]
        return "\n".join(texts)
    raise HTTPException(status_code=400, detail="Use PDF, DOCX, or TXT.")


@router.post("/resume/upload")
async def upload_resume(file: UploadFile = File(...)):
    data = await file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "Resume must be no larger than 5 MiB")
    try:
        text = (await run_in_threadpool(_text_from_upload,file.filename or "",data)).strip()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Cannot read this file. Use a valid, unencrypted PDF, DOCX or UTF-8 TXT.")
    if not text:
        raise HTTPException(status_code=400, detail="No text could be read from that file.")
    skills = _find_skills_in_text(text, _load_skills_config())
    formatting={"images":0,"tables":None,"columns":None,"layout_scope":"Text heuristics; original layout requires review"}
    if (file.filename or '').lower().endswith('.pdf'):
        from pypdf import PdfReader
        reader=PdfReader(BytesIO(data));formatting['images']=sum(len(p.images) for p in reader.pages);formatting['pages']=len(reader.pages)
    elif (file.filename or '').lower().endswith('.docx'):
        import zipfile,xml.etree.ElementTree as ET
        with zipfile.ZipFile(BytesIO(data)) as archive:
            root=ET.fromstring(archive.read('word/document.xml'));ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
            formatting['tables']=sum(1 for _ in root.iter(ns+'tbl'));formatting['images']=sum(name.startswith('word/media/') for name in archive.namelist());formatting['columns']=max([int(e.attrib.get(ns+'num','1')) for e in root.iter(ns+'cols')]+[1])
    return {"ok": True, "filename": file.filename, "resume_text": text, "skills": skills, "chars": len(text),"formatting":formatting,**organize_resume(text,skills)}


@router.post("/resume/check")
async def check_resume(request: ResumeCheckRequest):
    result = check_ats(
        resume_text=request.resume_text,
        jd_text=request.jd_text or "",
        mandatory_skills=[s.model_dump() for s in (request.mandatory_skills or [])],
        nice_to_have_skills=[s.model_dump() for s in (request.nice_to_have_skills or [])],
    )
    return result


class ResumeTextRequest(BaseModel):
    resume_text: str

@router.post("/resume/text")
def parse_resume_text(request: ResumeTextRequest):
    if len(request.resume_text.encode()) > 5 * 1024 * 1024:
        raise HTTPException(413, "Resume text is too large")
    skills=_find_skills_in_text(request.resume_text, _load_skills_config())
    return {"ok": True, "skills": skills,**organize_resume(request.resume_text,skills)}
