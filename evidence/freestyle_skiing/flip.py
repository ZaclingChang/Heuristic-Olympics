import math
import numpy as np
from olympics.sdk.policy_api import AthletePolicy

class SubmittedPolicy(AthletePolicy):
    name='Somersault'
    def reset(self,meta):
        self.low=meta['action_low']
        self.high=meta['action_high']
        self.push=self.touch=None
    def act(self,o):
        g=self.tuning.get
        t=o['time'][0]
        x,y,z=o['root_pos']
        u,v,w=o['root_linvel']
        h=o['height_above_snow'][0]
        qw,qx,qy,qz=o['root_quat']
        pitch=math.atan2(2*(qw*qy-qx*qz),1-2*(qy*qy+qx*qx))
        r=min(1,t/g('ramp',.5))
        knee=g('knee',1.2)
        hip=g('hip',-.8)
        ankle=g('ankle',-.55)
        waist=g('waist',.25)
        shoulder=.2
        elbow=1.28
        angle=.2
        if x>=-g('distance',1.45) and self.push is None:
            self.push=t
        if self.push is not None:
            dt=t-self.push
            hip=g('extend',-.25)
            knee=g('straight',.05)
            ankle=g('toe',.04)
            waist=g('flex',.05)
            shoulder=g('swing',-.9)
            if dt>=g('hold',.18):
                hip=g('tuck',-2.05)
                knee=g('bend',2.4)
                ankle=g('tight',-.4)
                waist=g('fold',.4)
                shoulder=g('grab',-.5)
                elbow=g('close',1.3)
                angle=g('open',.2)
            if self.touch is None and (o['landed'][0] or (x>2.5 and w+.488*u<0 and h<g('early',2.2))):
                self.touch=t
            if self.touch is not None:
                hip=g('landhip',-.8)
                knee=g('landknee',1.2)
                ankle=g('landankle',-.55)
                waist=g('landwaist',.1)
                shoulder=.2
                elbow=1.28
                angle=.2
        q=np.zeros(43)
        q[[15,29]]=shoulder
        q[[16,30]]=angle,-angle
        q[[18,32]]=elbow
        q[[23,37]]=1.047,-1.047
        q[[0,6]]=r*hip
        q[[3,9]]=r*knee
        q[[4,10]]=r*ankle
        q[14]=r*waist
        return np.clip(q,self.low,self.high)
