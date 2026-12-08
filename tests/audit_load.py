from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from time import perf_counter
import json
from pathlib import Path

paths=['/','/paquetes','/portafolio','/servicios/media','/contacto']
def request(i):
    start=perf_counter()
    try:
        with urlopen('http://127.0.0.1:8000'+paths[i%len(paths)],timeout=15) as r:
            r.read()
            return r.status,(perf_counter()-start)*1000
    except Exception:
        return 0,(perf_counter()-start)*1000
results=[]
for concurrency in [1,5,10,20]:
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        rows=list(pool.map(request,range(100)))
    times=sorted(t for _,t in rows)
    results.append(dict(concurrency=concurrency,requests=len(rows),errors=sum(s!=200 for s,_ in rows),p50_ms=round(times[49],2),p95_ms=round(times[94],2)))
Path('audit-results').mkdir(exist_ok=True)
Path('audit-results/load.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
assert all(r['errors']==0 for r in results)
