"""Recheck several top candidates on the same development starts."""
import json,sys,multiprocessing as mp,runpy,hashlib
from pathlib import Path
import numpy as np
import search,launch
def save(source,label,q):
    template=Path(source).read_text().splitlines()
    template=[('P = '+repr(q[:42])) if line.startswith('P =') else line for line in template]
    if len(q)>43:
        template=[('BASE = '+repr(q[43:85])) if line.startswith('BASE =') else line for line in template]
        template.append('RAMP = '+repr(q[85:]))
    template.append('EXTRA = '+repr(q[42:43]))
    path=Path('candidates')/(label+'.py')
    path.parent.mkdir(exist_ok=True)
    path.write_text('\n'.join(template)+'\n')
    return path
if __name__=='__main__':
    label,src,source,ids,workers,first,ns=sys.argv[1:]
    workers,first,ns=map(int,(workers,first,ns))
    ids=list(map(int,ids.split(',')))
    qs=[json.loads(Path(source+'.jsonl').read_text().splitlines()[i])['q'] for i in ids]
    module=search if len(qs[0])==43 else launch
    module.Policy=runpy.run_path(src)['SubmittedPolicy']
    seeds=list(range(first,first+ns))
    for seed in seeds:module.start(seed)
    with mp.get_context('fork').Pool(workers) as pool,open(label+'.jsonl','x') as f:
        for idx,q in zip(ids,qs):
            path=save(src,source+str(idx),q)
            results=pool.map(module.run,[(s,q,640) for s in seeds],chunksize=1)
            print(json.dumps(dict(idx=idx,path=str(path),results=results,sha256=hashlib.sha256(path.read_bytes()).hexdigest())),file=f,flush=True)
            print(idx,sum(bool(d.get('ok',d['n']==640)) for d in results),[(d['n'],d.get('t',d['x']),d.get('cost',0)) for d in results],flush=True)
