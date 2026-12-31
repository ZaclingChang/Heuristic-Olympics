"""Rerun logged attempts from an event directory, e.g. replay.py LOG 0 10."""
from run import run
import json,sys
log=sys.argv[1]
start=int(sys.argv[2]) if len(sys.argv)>2 else 0
stop=int(sys.argv[3]) if len(sys.argv)>3 else None
for i,line in enumerate(open(log)):
    if i<start: continue
    if stop is not None and i>=stop: break
    old=json.loads(line)
    new=run((old['policy'],old['params'],old['seed'],0))
    for field in ('valid','raw','progress','fouls','metrics','gates'):
        assert new[field]==old[field], (i,field,new[field],old[field])
    print(i,new['valid'],new['raw'],flush=True)
