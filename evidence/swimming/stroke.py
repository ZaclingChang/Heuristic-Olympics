import numpy as np, math
from olympics.sdk import AthletePolicy
P=[3.0,.31,-.10,.24,1.,.10,.0,1.35,-1.,1.35,.55,.55,1.57,1.25,.45,-.5,0.,0.,0.,0.,0.,0.,0.]
END=[1.25,2.61,.52,1.83,0.,.4,.18]
class SubmittedPolicy(AthletePolicy):
    name='Tide'
    def reset(self,m):
        self.lo,self.hi=m['action_low'],m['action_high']
        self.yaw=0.
    def act(self,o):
        hz,hip,bend,knee,kph,ank,wp,f,p,pa,r,ra,rph,e,ea,eph,yaw,ya,yph,ky,kh,kr,ks,*fine=getattr(self,'p',P)
        t=o['time'][0]; c=math.cos
        phi,leg,warp,k2,kph2,lean1,lean2=fine[8:] if len(fine)>8 else (0.,)*7
        w,x,y,z=o['root_quat']
        self.yaw+=.18*(2*(y*z-w*x)-self.yaw)
        u=np.clip(ky*o['root_pos'][1]+kh*self.yaw+kr*o['pool_current'][1],-.36,.36)
        a=np.zeros(43)
        a[13]=u
        a[14]=wp
        a[23],a[37]=1.,-1.
        for i,s in [(0,1),(1,-1)]:
            h=math.tau*hz*t+i*math.pi+leg
            q=math.tau*f*t+phi
            q+=warp*math.sin(q)
            a[14]=wp+lean1*c(q)+lean2*math.sin(q)
            j=6*i; b=15+14*i
            a[j]=bend+hip*c(h)+k2*c(2*h+kph2)
            a[j+3]=knee*(1+c(h+kph))
            a[j+4]=ank
            a[b]=p+pa*c(q)+ks*u*s
            a[b+1]=s*(r+ra*c(q+rph))
            a[b+2]=s*(yaw+ya*c(q+yph))
            a[b+3]=e+ea*c(q+eph)
            if fine:
                # Shape the catch and lift separately from the fundamental.
                c2,s2=c(2*q),math.sin(2*q)
                for j in range(4):
                    a[b+j]+=(s if j in (1,2) else 1)*(fine[2*j]*c2+fine[2*j+1]*s2)
        dist=25.-o['root_pos'][0]
        gate,shoulder,spread,elbow,arch,kick,blend=getattr(self,'end',END)
        if dist<gate:
            v=min(1.,(gate-dist)/blend)
            for j in [0,6]:
                a[j:j+6]*=1.-v*(1.-kick)
            a[13]*=1.-v
            a[25:29]=-1.37*v
            a[39:43]=1.37*v
            a[14]+=v*(arch-a[14])
            for b,s in [(15,1),(29,-1)]:
                a[b:b+4]+=v*(np.array([shoulder,s*spread,0.,elbow])-a[b:b+4])
        return np.clip(a,self.lo,self.hi)
