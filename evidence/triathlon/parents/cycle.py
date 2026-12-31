import math
import numpy as np
from olympics.sdk import AthletePolicy
P=[1.2201682506199778, 1.068554851932079, 2.2367090104465435, 2.192954528514842, 0.4291892222476932, 28.878399168820934, 9.081505920687592, 4.330135280818038, 9.539000286277155, 5.024001873717563, 0.43035295652824834, 0.11283802366789907, 3.707610043827233, 1.0714865196463936, 0.3367201095339922, 0.5, 0.5775752825949211, 0.15115464776864793, 0.22707973288905609, 0.27236474726016, 0.16881950081024846, 0.8896228264559318, 0.04947967649146073, 0.11158246816699513, -0.006144134294028944, 10.658352266796122, 0.0]
class SubmittedPolicy(AthletePolicy):
    name='Track rider'
    def reset(self,m):
        self.lo,self.hi=m['action_low'],m['action_high']
        self.base=np.zeros(43)
        self.base[[23,37,14,15,29,16,30,18,32]]=[1.04,-1.04,.1,-.49,-.49,.106,-.106,.247,.247]
        self.rate=0.
    def act(self,o):
        lead,hip,knee,ankle,bias,kp,kd,ky,kh,v0,sm,cap,wr,diff,wgt,wp,hl,kl,rk,rd,ry,rh,rw,ds,dv,top,brake=getattr(self,'p',P)
        v=max(0,o['bike_linvel'][0])
        mix=max(0,min(1,(v-4.)/3.))
        kp*=1+mix*(rk-1)
        kd*=1+mix*(rd-1)
        ky*=1+mix*(ry-1)
        kh*=1+mix*(rh-1)
        wr*=1+mix*(rw-1)
        lead-=brake*max(0,min(2,v-top))
        a=self.base.copy()
        t=o['crank_angle'][0]+lead
        c,s=math.cos(t),math.sin(t)
        for i,sign in [(0,1),(6,-1)]:
            a[i]=-1.31+hl+hip*sign*(-.75*c+.88*s)
            a[i+3]=1.48+kl+knee*sign*(-.32*c-.95*s)
            a[i+4]=bias+ankle*sign*(.58*c+.38*s)
        roll,_,yaw=o['bike_rpy']
        v=max(0,o['bike_linvel'][0])
        self.rate+=sm*(o['bike_roll_rate'][0]-self.rate)
        u=(-kp*roll-kd*self.rate+ky*o['bike_pos'][1]+kh*yaw)/(v0+v*v)
        u-=mix*(ds*o['steer_angle'][0]+dv*o['steer_vel'][0])
        u=min(cap,max(-cap,u))
        a[12]=wgt*u
        a[13]=wr*roll
        a[14]=wp
        a[15]+=diff*u
        a[29]-=diff*u
        return np.clip(a,self.lo,self.hi)
