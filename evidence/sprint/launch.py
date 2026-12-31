"""Launch search. Prioritize distance after the transition and stable stride."""
import copy, functools, sys, json, multiprocessing as mp, runpy
from pathlib import Path
import numpy as np, mujoco
from olympics.events.sprint_100m.event import EVENT_CLS
import reference as base

@functools.lru_cache(None)
def start(seed):
    assert 62000<=seed<70000
    e=EVENT_CLS()
    o,m=e.reset(seed)
    p=base.SubmittedPolicy()
    p.reset(m)
    while not o['gun_fired'][0]:o,done,_=e.step(p.act(o))
    assert not done and p.n==0
    return e,o,p

def run(spec):
    seed,q,N=spec
    e,o,p=start(seed)
    d=copy.copy(e.data)
    a=copy.deepcopy(p)
    a.__class__=Policy
    Policy.act.__globals__['P']=q[:42]
    Policy.act.__globals__['EXTRA']=q[42:43]
    Policy.act.__globals__['BASE']=q[43:85]
    Policy.act.__globals__['RAMP']=q[85:]
    states=[]
    while a.n<N:
        e.apply_action(e.model,d,a.act(o))
        mujoco.mj_step(e.model,d,nstep=e.n_substeps)
        o=e.get_obs(e.model,d)
        x,y,z=o['root_pos']
        r,b,h=o['root_quat'][1:]*2
        if z<.64 or abs(y)>.43 or abs(r)>.32 or abs(b)>.39 or abs(h)>.48:break
        if a.n>N-48 and a.n%8==3:
            sign=1 if a.n%16==11 else -1
            states.append([y,z,r*sign,b,h*sign,a.speed,a.v[1]*sign])
    if a.n<N:score=-5+x*.4
    else:
        dev=np.abs(np.array(states)-[0,.77,-.01,.125,-.095,2.49,-.06])
        cost=dev.mean(axis=0)@[1.85,5,2.3,2.5,.88,.68,.75]
        score=x-cost
    return dict(seed=seed,n=a.n,x=round(float(x),4),v=round(float(a.speed),3),y=round(float(y),3),score=round(float(score),5))

def search(label,source,parent,idx,first,ns,workers,N,pop,gens,batch,scale,rngid):
    global Policy
    Policy=runpy.run_path(source)['SubmittedPolicy']
    rng=np.random.default_rng(rngid)
    q=json.loads(Path(parent+'.jsonl').read_text().splitlines()[idx])['q']
    if len(q)==43:q+=base.BASE+[65.,75.]
    sigma=np.array([0,.012,.10,.06,.05,.035,.07,.032,.08,.04,.08,.2,.15,.008,.15,.008,.14,.007,.04,.05,.06,.095,.12,.006,.16,.009,.018,.045,.16,.18,.12,.16,.055,.034,.06,.1,.025,.025,.065,.065,.025,.025,15.,14.])*scale
    seeds=list(range(first,first+ns))
    for seed in seeds:start(seed)
    elite=[np.array(q)]
    with mp.get_context('fork').Pool(workers) as pool,open(label+'.jsonl','x') as f:
        for g in range(gens):
            group=[seeds[(g+i*3)%ns] for i in range(batch)]
            mean=np.mean(elite,axis=0)
            qs=[elite[0],mean]
            for i in range(pop-2):
                z=mean.copy() if rng.random()<.70 else elite[rng.integers(len(elite))].copy()
                z[43:]+=rng.normal(size=len(sigma))*rng.uniform(.24,1.18)*sigma*(1-.6*g/gens)
                z[43+21]=np.clip(z[43+21],.15,.75)
                z[85]=np.clip(z[85],10,70)
                z[86]=np.clip(z[86],22,100)
                qs.append(z)
            qs=[z.tolist() for z in qs]
            ds=pool.map(run,[(s,z,N) for z in qs for s in group],chunksize=1)
            rows=[]
            for i,z in enumerate(qs):
                results=ds[i*batch:(i+1)*batch]
                scores=[r['score'] for r in results]
                row=dict(id=g*pop+i,q=z,results=results,score=.70*np.mean(scores)+.30*min(scores))
                print(json.dumps(row),file=f,flush=True)
                rows.append(row)
            rows.sort(key=lambda r:-r['score'])
            elite=[np.array(r['q']) for r in rows[:max(2,pop//6)]]
            print(g,[(r['id'],round(float(r['score']),3),[(d['x'],d['v'],d['y']) for d in r['results']]) for r in rows[:2]],flush=True)

if __name__=='__main__':
    label,src,parent,*args=sys.argv[1:]
    search(label,src,parent,*map(int,args[:-2]),float(args[-2]),int(args[-1]))
