"""Job extraction with exact source quote validation and explicit local fallback."""
from backend.services.gemini import generate_json, status, failure_reason
from collections import OrderedDict
from copy import deepcopy
from hashlib import sha256
from threading import Lock
from time import monotonic

# Process-local, bounded, short-lived cache of job requirements only. Candidate
# profiles and resumes never enter this cache. Failed provider calls aren't cached.
_cache = OrderedDict()
_cache_lock = Lock()

SCHEMA = {"type":"OBJECT","properties":{"skills":{"type":"ARRAY","items":{"type":"OBJECT","properties":{"name":{"type":"STRING"},"priority":{"type":"STRING","enum":["required","preferred"]},"evidence_text":{"type":"STRING"}},"required":["name","priority","evidence_text"]}}},"required":["skills"]}

def extract_skills(jd):
    cache_key = sha256((status()['model'] + '\0' + jd[:15000]).encode()).hexdigest()
    with _cache_lock:
        cached = _cache.get(cache_key)
        if cached and cached[0] > monotonic():
            _cache.move_to_end(cache_key)
            skills, details = deepcopy(cached[1])
            return skills, {**details, 'cache_hit': True}
        _cache.pop(cache_key, None)
    metadata = {"provider":"local_catalog", "fallback":True}
    try:
        result = generate_json("Extract only explicitly stated technical and interpersonal job requirements. Return a short canonical skill name, required/preferred priority and an exact contiguous source quote for every skill. Never invent requirements.", {"job_description":jd[:15000]}, SCHEMA)
        skills = result["skills"]
        if not isinstance(skills,list) or len(skills)>100:
            raise ValueError("Invalid skills")
        output=[]
        for item in skills:
            name=item["name"].strip(); quote=item["evidence_text"].strip()
            if not name or len(name)>100 or not quote or len(quote)>600 or quote.casefold() not in jd.casefold() or item["priority"] not in {"required","preferred"}:
                raise ValueError("Invalid evidence")
            output.append({**item,"name":name,"original_phrase":quote,"confidence":"review recommended"})
        details={"provider":getattr(result,"provider_model",None) or status()["model"],"requested_model":status()["model"],"fallback":False,"sent_fields":["job_description"],"cache_hit":False}
        with _cache_lock:
            _cache[cache_key]=(monotonic()+300,deepcopy((output,details)))
            while len(_cache)>128:_cache.popitem(last=False)
        return output,details
    except Exception as error:
        return None,{**metadata,"reason":failure_reason(error)}
