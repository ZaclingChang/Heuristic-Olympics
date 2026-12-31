"""Run full standard-sensor attempts from the event directory."""
import argparse, importlib, json, math, time
from pathlib import Path
import numpy as np
from olympics.core.runner import load_policy_from_spec
from dataclasses import asdict

EVENT=Path.cwd().name
cls=importlib.import_module('olympics.events.'+EVENT+'.event').EVENT_CLS

def angles(o):
    w,x,y,z=o['root_quat']
    pitch=math.atan2(2*(w*y-x*z),1-2*(y*y+x*x))
    yaw=math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
    roll=math.asin(max(-1,min(1,2*(w*x+y*z))))
    return pitch,yaw,roll

def trace(o):
    t=o['time'][0]
    p,y,r=angles(o)
    x,l,h=o.get('slope_pos',o['root_pos'])
    u,v,w=o.get('slope_vel',o['root_linvel'])
    a,b,c=o['root_angvel']
    q=o['joint_pos']
    f=o['left_foot_pos']
    ft=o['right_foot_pos']
    pitch=math.atan2(o['torso_xmat'][2],o['torso_xmat'][8])
    if 'slope_pos' in o:
        extra=[f[1],ft[1],*o['ski_edge_angles'],o['gates_passed'][0]]
    else:
        extra=[f[0]-x,f[2]-h,o.get('height_above_snow',o.get('height_above_slope'))[0],o['airborne'][0],o.get('landed',o.get('phase'))[0]]
    print(' '.join(f'{i:6.2f}' for i in [t,x,l,h,u,v,w,p,y,r,a,b,c,pitch,q[0],q[3],q[4],*extra]))

def run(job):
    script,params,seed,stride=job
    assert 61000<=seed<=61999
    e=cls()
    pol=load_policy_from_spec(script+':SubmittedPolicy')
    if params or not hasattr(pol,"tuning"): pol.tuning=params.copy()
    start=time.perf_counter()
    o,m=e.reset(seed=seed)
    m.pop('seed',None)
    pol.reset(m)
    if stride: print('     t      x      y      z     vx     vy     vz  pitch    yaw   roll     wx     wy     wz  torso    hip   knee  ankle  footX  footZ  clear    air  phase')
    done=False
    gates=[]
    while not done:
        if stride and e.step_count%stride==0: trace(o)
        act=pol.act(o)
        assert act.shape==(43,) and np.all(np.isfinite(act)) and (act<=m['action_high']).all() and (act>=m['action_low']).all()
        o,done,_=e.step(act)
        if 'gates_passed' in o and o['gates_passed'][0]>len(gates):
            gates.append([round(float(i),4) for i in (o['time'][0],o['slope_pos'][1],o['left_foot_pos'][1],o['right_foot_pos'][1],*o['slope_vel'])])
    if stride: trace(o)
    result=e.finalize()
    e.close()
    return dict(**getattr(pol,"report",{}),policy=script,params=params,seed=seed,valid=bool(result.valid),raw=result.raw_score if np.isfinite(result.raw_score) else None,progress=result.partial_progress,fouls=[asdict(f) for f in result.fouls],metrics=result.metrics,gates=gates,seconds=round(time.perf_counter()-start,3))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('script')
    p.add_argument('seed',type=int)
    p.add_argument('stride',type=int,nargs='?',default=10)
    p.add_argument('params',nargs='?',default='{}')
    a=p.parse_args()
    print(json.dumps(run((a.script,json.loads(a.params),a.seed,a.stride)),ensure_ascii=False))
