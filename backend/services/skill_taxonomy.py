"""Exact ESCO concept resolution, with bounded public-data caching.

European Commission ESCO. A concept match normalizes terminology; it does not
establish that a candidate possesses the skill. No candidate data is sent.
"""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from time import monotonic
from datetime import datetime, timezone
import re
import httpx

_cache=OrderedDict()
_lock=Lock()

def _key(value):
    return re.sub(r'\s+',' ',value.casefold()).strip()

def _same(query,label):
    label=re.sub(r'\s*\((?:computer programming|programming language|software)\)\s*$','',label,flags=re.I)
    return _key(query)==_key(label)

def cached(skill):
    with _lock:
        item=_cache.get(_key(skill))
        return dict(item[1]) if item and item[0]>monotonic() else None

def resolve(skill):
    previous=cached(skill)
    if previous: return previous
    result={'query':skill,'provider':'ESCO','status':'unmatched','source':'https://esco.ec.europa.eu/','fetched_at':datetime.now(timezone.utc).isoformat()}
    try:
        response=httpx.get('https://ec.europa.eu/esco/api/search',params={'text':skill,'type':'skill','language':'en','limit':10},timeout=8)
        response.raise_for_status()
        matches=[x for x in response.json().get('_embedded',{}).get('results',[]) if _same(skill,x.get('title','')) and str(x.get('uri','')).startswith('http://data.europa.eu/esco/skill/')]
        unique={m['uri']:m for m in matches}
        if len(unique)==1:
            concept=next(iter(unique.values()))
            result.update(status='matched',label=concept['title'],uri=concept['uri'],match_method='exact label after programming-language qualifier normalization')
        elif unique: result['status']='ambiguous'
    except (httpx.HTTPError,ValueError,TypeError): result['status']='unavailable'
    with _lock:
        _cache[_key(skill)]=(monotonic()+(3600 if result['status']!='unavailable' else 30),result)
        _cache.move_to_end(_key(skill))
        while len(_cache)>512: _cache.popitem(last=False)
    return dict(result)

def resolve_many(skills):
    names=list(dict.fromkeys(str(s).strip()[:100] for s in skills if str(s).strip()))[:40]
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(resolve,names))
