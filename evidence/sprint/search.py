"""Sprint oscillator search. Only screen physics, then check full events independently."""
import copy, functools, sys, json, itertools, multiprocessing as mp, time, runpy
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
    while p.n<65:o,done,_=e.step(p.act(o))
    assert not done
    return e,o,p

def run(spec):
    seed,q,length=spec
    e,o,p=start(seed)
    d=copy.copy(e.data)
    a=copy.deepcopy(p)
    a.__class__=Policy
    g=Policy.act.__globals__
    g['P']=q[:42]
    g['EXTRA']=q[42:]
    values=[]
    end=None
    while a.n<length:
        e.apply_action(e.model,d,a.act(o))
        mujoco.mj_step(e.model,d,nstep=e.n_substeps)
        o=e.get_obs(e.model,d)
        x,y,z=o['root_pos']
        r,b,h=2*o['root_quat'][1:]
        if abs(y)>.445 or z<.64 or abs(r)>.35 or abs(b)>.42 or abs(h)>.58:break
        if a.n>=144 and a.n%4==0:
            values.append([x,y,z,r,b,h,a.speed,a.v[1]])
        if x>=25 and end is None:end=a.n*.02-(x-25)/a.speed
        if end and a.n*.02>end+.36:break
    m=np.array(values)
    if len(m)>8:
        s=np.std(m[-32:,1:7],axis=0)
        dev=np.mean(abs(m[4:,1:]-m[:-4,1:]),axis=0)
        cost=dev@[1,3,1,1,.45,.6,.25]+s@[1.4,1,1,1,.4,.7]+abs(m[:,1]).mean()*.4
    else:cost=1.5
    t=end or (a.n*.02+max(0,25-x)/(max(.8,np.mean(m[-20:,6])) if len(m) else 1.))
    ok=(a.n==length or (end and a.n*.02>end+.35))
    score=12-t-cost*1.25 if ok else -3+min(x,25)*.1-cost
    return dict(seed=seed,n=a.n,x=round(float(x),3),t=round(float(t),4),cost=round(float(cost),4),score=round(float(score),5),speed=round(float(a.speed),3),ok=bool(ok))

def batch(pool,f,qs,seeds,length,k=0):
    ds=pool.map(run,[(s,q,length) for q in qs for s in seeds],chunksize=1)
    rows=[]
    for j,q in enumerate(qs):
        parts=ds[j*len(seeds):(j+1)*len(seeds)]
        score=np.mean([v['score'] for v in parts])*.75+min(v['score'] for v in parts)*.25
        row=dict(id=k+j,q=q,results=parts,score=float(score))
        print(json.dumps(row),file=f,flush=True)
        rows.append(row)
    return sorted(rows,key=lambda r:-r['score'])
def main():
    global Policy
    label,src,workers,first,ns,N,*args=sys.argv[1:]
    Policy=runpy.run_path(src)['SubmittedPolicy']
    workers,first,ns,N=map(int,(workers,first,ns,N))
    seeds=list(range(first,first+ns))
    for s in seeds:start(s)
    with mp.get_context('fork').Pool(workers) as pool,open(label+'.jsonl','x') as f:
        if not args:
            qs=[]
            for speed,cut in itertools.product((1.92,2.,2.06,2.12,2.18,2.24),(.11,.18,.25,.36,.5)):
                q=base.P.copy()
                q[31]=speed
                qs.append(q+[cut])
            rows=batch(pool,f,qs,seeds,N)
            for r in rows:print(r['id'],r['q'][31],r['q'][42],round(r['score'],3),[(z['t'],z['speed'],z['x']) for z in r['results']],flush=True)
        else:optimize(pool,f,seeds,N,*args)
def optimize(pool,f,seeds,N,source,idx,rngid,pop,gens,batch_size,scale):
    rng=np.random.default_rng(int(rngid))
    pop,gens,batch_size=map(int,(pop,gens,batch_size))
    initial=np.array(json.loads(Path(source+'.jsonl').read_text().splitlines()[int(idx)])['q'])
    sigma=np.array([0,.013,.12,.045,.025,.027,.07,.011,.045,.02,.085,.24,.16,.007,.17,.008,.13,.007,.03,.045,.07,.0,.13,.006,.18,.009,.018,.043,.17,.21,.13,.073,.044,.033,.06,.092,.06,.06,.09,.09,.027,.027,.06])*float(scale)
    elite=[initial]
    for generation in range(gens):
        batch_seeds=[seeds[(generation+3*i)%len(seeds)] for i in range(batch_size)]
        mean=np.mean(elite,axis=0)
        candidates=[elite[0],mean]
        for j in range(pop-2):
            p=(mean if rng.random()<.65 else elite[rng.integers(len(elite))]).copy()
            p+=sigma*rng.uniform(.2,1.15)*rng.normal(size=len(p))*(1-.55*generation/gens)
            p[-1]=np.clip(p[-1],.065,.26)
            candidates.append(p)
        rows=batch(pool,f,[p.tolist() for p in candidates],batch_seeds,N,pop*generation)
        elite=[np.array(r['q']) for r in rows[:max(2,pop//5)]]
        print(generation,sum(all(z['ok'] for z in r['results']) for r in rows),[(r['id'],round(r['score'],3),[(z['t'],z['cost']) for z in r['results']]) for r in rows[:2]],flush=True)

if __name__=='__main__':main()
