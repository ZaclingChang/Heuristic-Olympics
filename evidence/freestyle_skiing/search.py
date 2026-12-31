"""Reproducible cross-entropy search over hand-designed controller gains."""
from run import run, EVENT
import json,multiprocessing,sys,math
import numpy as np

def score(r):
    m=r['metrics']
    if EVENT=='alpine_skiing':
        if r['valid']:
            margins=[.75-max(abs(y-target) for y in gate[1:4]) for gate,target in zip(r['gates'],[1,-1,1,-1,.8])]
            return 12.+(9-r['raw'])*1.2+4*min(margins)+sum(margins)*.5
        return m['gates_passed']+m['max_s_m']/44-min(1,abs(m['final_y_m']-(-1)**m['gates_passed']*.6))*.5
    if EVENT=='ski_jumping':
        if r['valid']: return 10+1.25*r['raw']
        return .45*m['jump_distance_m']+.6*m['max_height_above_slope_m']
    if r['valid']: return r['raw']
    return 35*r['progress']+5*m['peak_air_height_m']+min(m['air_rotation_deg']/40.,10.)-m['settle_mean_tilt_deg']*.08

def optimize(config):
    p=json.load(open(config))
    out=config.removesuffix('.json')
    keys=list(p['grid'])
    start,sd,lo,hi=np.array(list(p['grid'].values())).T
    center=start.copy()
    dev=sd.copy()
    rng=np.random.default_rng(p['rng'])
    with open(out+'.jsonl','x') as f, multiprocessing.Pool(p['workers']) as pool:
        for gen in range(p['gens']):
            candidates=np.clip(center+rng.normal(size=(p['pop'],len(keys)))*dev,lo,hi).round(5)
            candidates[0]=center.round(5)
            seeds=range(p['seed']+p['per']*gen,p['seed']+p['per']*(gen+1))
            jobs=[(p['script'],dict(p.get('fixed',{}),**dict(zip(keys,params.tolist()))),s,0) for params in candidates for s in seeds]
            vals=[]
            successes=0
            for i,r in enumerate(pool.imap(run,jobs)):
                c=i//p['per']
                successes+=r['valid']
                vals.append(score(r))
                print(json.dumps(dict(r,gen=gen,candidate=c,objective=vals[-1])),file=f,flush=True)
            means=np.mean(np.array(vals).reshape(-1,p['per']),axis=1)
            indices=np.argsort(-means)[:p['elite']]
            elite=candidates[indices]
            center=.3*center+.7*elite.mean(axis=0)
            dev=np.maximum(sd*p.get('floor',.22),dev*.45+elite.std(axis=0)*.55)
            print(gen,successes,len(jobs),round(float(means[indices[0]]),2),dict(zip(keys,elite[0].tolist())),flush=True)

if __name__=='__main__': optimize(sys.argv[1])
