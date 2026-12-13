"""Public employer-board adapters. Discovery never implies submission authority."""
import html,re
from urllib.parse import urlsplit

def destination(value):
    parsed=urlsplit(value)
    if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password:raise ValueError('Invalid application destination')
    return value

def plain(value):return html.unescape(re.sub('<[^>]+>',' ',value or '')).strip()
async def fetch_source(client,provider,board):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',board):raise ValueError('Invalid board identifier')
    if provider=='greenhouse':
        response=await client.get(f'https://boards-api.greenhouse.io/v1/boards/{board}/jobs',params={'content':'true'});response.raise_for_status();payload=response.json();rows=payload['jobs']
        if not isinstance(rows,list) or payload.get('meta',{}).get('total',len(rows))!=len(rows):raise ValueError('Incomplete source snapshot')
        return [{'id':str(j['id']),'source':provider,'company':board,'title':j['title'],'location':(j.get('location') or {}).get('name',''),'description':plain(j.get('content',''))[:20000],'url':destination(j['absolute_url']),'mode':'handoff','source_posted_at':None,'source_updated_at':j.get('updated_at')} for j in rows]
    if provider!='lever':raise ValueError('Unsupported source')
    jobs=[];seen=set()
    for page in range(20):
        response=await client.get(f'https://api.lever.co/v0/postings/{board}',params={'mode':'json','limit':100,'skip':page*100});response.raise_for_status();rows=response.json()
        if not isinstance(rows,list):raise ValueError('Invalid Lever response')
        for item in rows:
            if item['id'] in seen:raise ValueError('Repeated page; snapshot incomplete')
            seen.add(item['id']);categories=item.get('categories') or {}
            description='\n'.join([item.get('descriptionPlain') or plain(item.get('description',''))]+[plain(block.get('text',''))+'\n'+plain(block.get('content','')) for block in item.get('lists',[])]+[item.get('additionalPlain') or plain(item.get('additional',''))])
            jobs.append({'id':str(item['id']),'source':provider,'company':board,'title':item['text'],'location':categories.get('location',''),'employment_type':categories.get('commitment',''),'work_mode':item.get('workplaceType',''),'description':description[:20000],'url':destination(item['applyUrl']),'mode':'handoff','source_posted_at':None,'source_updated_at':None})
        if len(rows)<100:return jobs
    raise ValueError('Source exceeds bounded snapshot; no closure decisions made')
