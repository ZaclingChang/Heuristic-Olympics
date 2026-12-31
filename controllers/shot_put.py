import numpy as np
from olympics.sdk import AthletePolicy
P=[28, 25, -0.7364807958727702, -0.49663389441242434, -0.2825292579974327, -0.3153602570927849, 0.32732050201894625, 0.0, 0.7270693067948778, 0.0, 0.0, -0.09143859176676167, 0.78, 0.055, -0.04139249037081951, 0.0, 0.0, 15, 1.4809528351836014, 1.8519177836203529, -1.4605037629511872, -0.4744455907913203, -0.07385538782966058, 26, 26, -0.0481789911279454]
class SubmittedPolicy(AthletePolicy):
    name='swing'
    def reset(self,meta):
        self.lo,self.hi=meta['action_low'],meta['action_high']
        names=meta['actuator_names']
        assert meta['action_dim']==44 and len(names)==43 and [names[i] for i in (4,12,29,32)]==['left_ankle_pitch_joint','waist_yaw_joint','right_shoulder_pitch_joint','right_elbow_joint']
        self.n=0
    def act(self,o):
        R,E,B,W,C,S,Y,D,L,K,H,A,F,G,V,J,T,N,X,Q,U,M,Z,O,I,AA=P
        n=self.n
        self.n+=1
        a=np.zeros(44)
        a[23]=1.04
        a[37]=-1.04
        a[15:19]=[.2,.2,0,1.27]
        a[29:33]=[.2,-.2,0,1.27]
        if n<R+D:
            a[29:35]=[-3,C,Y,B if n>=E else 1.27,0,W]
            a[12]=S
            a[15]=L+.2
        if n<N:
            a[29:35]=[X,M,0,Q,0,U]
            a[12]=Z
        elif n<R+D:
            if n<E:a[32]=Q
            if n<O:a[34]=U
            if n<I:a[12]=Z
            a[14]=AA
        a[43]=n>=R
        a[[0,6]]=H
        a[[3,9]]=K
        a[[4,10]]=A if n<R else V+F*2*o['root_quat'][2]+G*o['root_angvel'][1]
        return np.clip(a,self.lo,self.hi)
