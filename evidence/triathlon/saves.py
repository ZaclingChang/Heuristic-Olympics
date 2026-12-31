"""Save only naturally reached first RUN observations, from full unmodified races."""
import numpy as np,mujoco as mj,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from olympics.events.triathlon.event import EVENT_CLS
from relay3 import SubmittedPolicy
flags=mj.mjtState.mjSTATE_INTEGRATION
def snap(s):
    e=EVENT_CLS();p=SubmittedPolicy()
    try:
        o,m=e.reset(s);m.pop('seed',None);p.reset(m)
        while not o['stage'][2]:
            o,done,_=e.step(p.act(o))
            if done:raise ValueError(s)
        x=np.zeros(mj.mj_stateSize(e.model,flags));mj.mj_getState(e.model,e.data,x,flags)
        np.savez_compressed('snapshots/'+str(s),x=x,t=e.t2_time,dt=o['stage_time'][0])
        print(s,e.t2_time,flush=True)
    finally:e.close()
if __name__=='__main__':
    Path('snapshots').mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as pool:list(pool.map(snap,range(61020,61036)))
