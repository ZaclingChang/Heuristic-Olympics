import numpy as np, math
from olympics.sdk import AthletePolicy
P=[4.022012919909477, 0.16036141930228776, -0.3412696732229625, 0.23984199443570747, -0.4218489424399383, 0.23486895023482673, -0.17310344375974634, 1.9919451714242475, 0.43379158821383285, 0.8179346322181256, 1.3422936224805508, 1.2631478739426816, -1.7878077383578117, 1.2708170811555504, 1.2307498759330293, -1.0361414166938052, -0.09653549539507507, 1.7109106398083458, -0.4733829303989715, -0.65, -1.6, -1.12, -1.0, 0.12154371736174976, 0.361992254756005, 0.008355126076349001, 0.14056036089024282, -0.040835127767899694, -0.0661909294844654, -0.3095267445711574, 0.5269893522598911, -0.6878245663506674, 0.7549912869777305, 0.07278212881343459, 0.04363165377038848, 0.679338359237022, 0.3994706199313803, -0.3832655596829716]
END=[1.28,-3.04,.54,1.5,.15,.75,.2]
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
