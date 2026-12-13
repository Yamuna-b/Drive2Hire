"""Shipped interview translations; no runtime translation call is required."""
from functools import lru_cache
from pathlib import Path
from typing import Literal
import json

Language=Literal['English','Tamil','Hindi','Telugu','Bengali']

@lru_cache(maxsize=1)
def translations():
    return json.loads((Path(__file__).resolve().parents[1]/'data'/'interview_locales.json').read_text(encoding='utf-8'))

def localize(key, item, language):
    if language=='English': return dict(item)
    row=translations().get(language,{}).get(key)
    if not row: raise ValueError('Missing shipped question translation')
    return {**item,**{k:row[k] for k in ('question','options','explanation')}}
