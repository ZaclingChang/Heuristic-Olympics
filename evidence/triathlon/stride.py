from saves import *
from olympics.events.triathlon.kinematics import RUN_FALL_TORSO_Z_M
import json,relay3,copy,multiprocessing as mp
# Apply small independent corrections for stance, step placement and cruise speed.
indices=[7,8,9,12,13,14,15,16,17,18,19,20,22,24,26,28,29,30,31,32,35]
scale=np.array([.003,.008,.004,.05,.005,.08,.005,.06,.009,.009,.018,.024,.048,.06,.008,.025,.036,.04,.045,.005,.028])
original=np.array(relay3.RunParams);cache={}
def init(s):
    e=EVENT_CLS();_,m=e.reset(s)
    with np.load(f'snapshots/{s}.npz') as z:
        mj.mj_setState(e.model,e.data,z['x'],flags)
        cache[s]=(e,m,float(z['t']))
def run(task):
    v,s=task
    e,m,start=cache[s];d=copy.copy(e.data)
    p=relay3.Run();p.reset(m)
    x=original.copy();x[indices]+=scale*np.asarray(v);relay3.RunParams=x
    tilt=offset=0;bid=e._torso_id
    for i in range(400):
        o=dict(stage_time=[d.time-start],root_pos=d.qpos[:3],root_quat=d.qpos[3:7],root_linvel=d.qvel[:3],root_angvel=d.qvel[3:6])
        d.ctrl[:]=p.act(o);d.xfrc_applied[:]=0.
        mj.mj_step(e.model,d,nstep=e.n_substeps)
        tilt=max(tilt,2*np.hypot(d.qpos[4],d.qpos[5]));offset=max(offset,abs(d.qpos[1]))
        if d.xpos[bid,0]>=56 or d.xpos[bid,2]<RUN_FALL_TORSO_Z_M or offset>1.8:break
    time=d.time-start;progress=d.xpos[bid,0]-44
    score=15-time-1.6*tilt-1.1*offset if progress>=12 else progress*.42-2*tilt-offset
    return [float(score),s,float(time),float(progress),float(tilt),float(offset)]
def emit(v):
    a=original.copy();a[indices]+=scale*np.array(v)
    return Path('relay3.py').read_text().replace('RunParams = '+repr(original.tolist()),'RunParams = '+repr(a.tolist()))
if __name__=='__main__':
    seeds=[61025,61031,61020,61022,61023,61026,61028,61034]
    for s in seeds:init(s)
    rng=np.random.default_rng(4092);m=np.zeros(len(indices));std=np.ones(len(m))
    with mp.get_context('fork').Pool(6) as pool,open('stride.jsonl','x') as f:
        def group(pop,ss):
            rs=pool.map(run,[(v,s) for v in pop for s in ss],chunksize=1)
            group=[]
            for j,v in enumerate(pop):
                rows=rs[j*len(ss):(j+1)*len(ss)];vals=[r[0] for r in rows]
                group.append([.6*np.mean(vals)+.4*min(vals),v.tolist(),rows])
            return sorted(group,reverse=True)
        print(group([m],seeds),flush=True)
        for g in range(15):
            pop=m+rng.normal(size=(16,len(m)))*std;pop[0]=m
            ss=seeds[:2]+[seeds[2+g%6],seeds[2+(g+2)%6]]
            res=group(pop,ss);print(json.dumps(res),file=f,flush=True)
            top=np.array([r[1] for r in res[:4]])
            m=.4*m+.6*top.mean(0);std=np.maximum(.25,.6*std+.4*top.std(0))
            print(g,res[0][0],np.round([r[2] for r in res[0][2]],2),flush=True)
        pop=[np.zeros(len(m))]+[np.array(json.loads(line)[0][1]) for line in open('stride.jsonl')]
        res=group(pop,seeds);json.dump(res,open('stride_eval.json','x'))
        Path('relay4.py').write_text(emit(res[0][1]))
