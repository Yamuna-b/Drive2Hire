"""Explainable preparation ranking, independent of the readiness percentage."""
import re

def prioritize(findings, jd, title, assessment=None):
    # Deduplicating lines stops copied page blocks from inflating frequency.
    lines=list(dict.fromkeys(line.strip().casefold() for line in jd.splitlines() if line.strip()))
    content='\n'.join(lines)
    for item in findings:
        pattern=r'(?<!\w)'+re.escape(item['skill'].casefold())+r'(?!\w)'
        count=len(re.findall(pattern,content))
        frequency=min(count,5)/5
        required=1.0 if item['category']=='required' else 0.5
        # Explicit occurrence in the role title is stronger than a body mention.
        relevance=1.0 if re.search(pattern,title.casefold()) else (0.7 if count else 0.3)
        sources=set(item['evidence'])
        public=any(s=='GitHub repositories' or s.endswith('topic activity') for s in sources)
        strength=min(1.0,(0.55 if public else 0)+ (0.2 if 'project evidence' in sources else 0)+ (0.15 if 'resume' in sources else 0)+ (0.1 if 'manually added profile skill' in sources else 0))
        results=[r for r in (assessment or {}).get('results',[]) if r['skill'].casefold()==item['skill'].casefold() and r.get('correct') is not None]
        tested=sum(bool(r['correct']) for r in results)/len(results) if results else None
        gap=1-strength
        if tested is not None: gap=0.65*gap+0.35*(1-tested)
        score=round(100*(0.4*required+0.2*frequency+0.15*relevance+0.25*gap),1)
        if item['status']=='matched' and (tested is None or tested>=0.75): score=round(score*0.35,1)
        item.update(priority_score=score,priority='High' if score>=70 else 'Medium' if score>=45 else 'Low',
                    priority_components={'requirement':required,'mention_count':count,'frequency':frequency,'role_relevance':relevance,'evidence_strength':round(strength,2),'assessment_fraction':tested,'gap':round(gap,3)})
    findings.sort(key=lambda x:x['priority_score'],reverse=True)
    return {'formula':'100 × (0.40 requirement + 0.20 frequency + 0.15 role relevance + 0.25 evidence/assessment gap); supported skills × 0.35',
            'frequency_cap':5,'scope':'Preparation priority, not hiring probability or verified competence.'}
