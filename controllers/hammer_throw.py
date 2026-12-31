import numpy as np
from olympics.sdk import AthletePolicy
# wind-up ticks, drive ticks, shoulder/elbow/wrist + waist for each phase, ankle targets
P=[26, 19, 1.4623364602429862, -0.697849083170449, 0.5729376602731054, 3.970424026528809, -2.4262310328547185, -0.22276588959257707, -2.5944522492964945, -0.26012302607381227, 0.06559324183285398, -1.13882232896173, -0.617816220063674, -0.12426492356269306, -0.06039165497468436, -0.041, 0.78, 0.055, 1.5681705674324156, 12, 0.06842380334050323, 0.07287101617659321, 0.0]
class SubmittedPolicy(AthletePolicy):
    name='G1 wire swing'
    def reset(self,meta):
        assert meta['action_dim']==44 and meta['actuator_names'][29]=='right_shoulder_pitch_joint'
        self.lo,self.hi=meta['action_low'],meta['action_high']
        self.n=0
    def act(self,o):
        p=getattr(self,'params',P);n=self.n;self.n+=1
        start,delay=p[:2];rel=start+delay
        a=np.zeros(44)
        a[23],a[37]=1.04,-1.04
        a[15:19]=[.2,.2,0,1.27]
        a[29:33]=[.2,-.2,0,1.27]
        if n<rel:
            i=2 if n<start else 8
            a[29:33]=p[i:i+4]
            a[34],a[12]=p[i+4:i+6]
            a[15]+=p[18]
            if start<=n<start+p[19]:a[32]=p[5]
            a[14]=p[20]
        a[43]=n>=rel
        a[[4,10]]=p[14] if n<rel else p[15]+2*p[16]*o['root_quat'][2]+p[17]*o['root_angvel'][1]
        a[[5,11]]=p[21] if n<rel else p[22]
        return np.clip(a,self.lo,self.hi)
