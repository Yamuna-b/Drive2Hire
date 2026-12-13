"""Measure backend HTTP round-trip only; excludes DOM, browser rendering and providers."""
import argparse, json, platform, statistics, time, urllib.request, subprocess
from pathlib import Path

def benchmark(url,payload,runs,warmup):
    samples=[]; failures=[]
    for i in range(warmup+runs):
        start=time.perf_counter()
        try:
            req=urllib.request.Request(url+'/job/analyse',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=45) as response: response.read()
            elapsed=(time.perf_counter()-start)*1000
            if i>=warmup:samples.append(elapsed)
        except Exception as exc:
            if i>=warmup:failures.append({'run':i-warmup,'error':type(exc).__name__})
    ordered=sorted(samples)
    def pct(p):
        if not ordered:return None
        pos=(len(ordered)-1)*p;lo=int(pos);hi=min(lo+1,len(ordered)-1)
        return ordered[lo]+(ordered[hi]-ordered[lo])*(pos-lo)
    return {'scope':'backend HTTP round trip; excludes DOM extraction and panel rendering','url':url,'platform':platform.platform(),'python':platform.python_version(),'processor':platform.processor(),'warmup':warmup,'attempts':runs,'successes':len(samples),'failures':failures,'mean_ms':statistics.mean(samples) if samples else None,'p50_ms':pct(.5),'p95_ms':pct(.95),'p99_ms':pct(.99),'raw_ms':samples,'payload_bytes':len(json.dumps(payload).encode())}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--url',default='http://127.0.0.1:8000');p.add_argument('--payload',required=True);p.add_argument('--runs',type=int,default=100);p.add_argument('--warmup',type=int,default=5);p.add_argument('--out',required=True);a=p.parse_args()
    if a.runs<1 or a.warmup<0:p.error('Invalid run count')
    result=benchmark(a.url,json.loads(Path(a.payload).read_text(encoding='utf-8')),a.runs,a.warmup)
    Path(a.out).write_text(json.dumps(result,indent=2),encoding='utf-8')
