"""Ice draw using measured ice conditions and release-velocity feedback."""
import numpy as np
from olympics.sdk.policy_api import AthletePolicy


STAND = np.zeros(44)
STAND[[15,16,18,23,29,30,32,37]] = [.2,.2,1.28,1.04,.2,-.2,1.28,-1.04]
STROKE = np.array([-.69733957,-.02186798,-.14074875,-.16084205,
                   -.09947521,.22029724,-.22864607])


class SubmittedPolicy(AthletePolicy):
    name = 'Button draw'
    params = [.185,.37,.046,-.012,-.037,-.098,0,0,.327,.98,0,0]

    def reset(self, meta):
        self.low, self.high = meta['action_low'], meta['action_high']
        self.hip, self.yaw = -.32, -.065

    def act(self, o):
        recover,kp,kd,extra,fall,shift = self.params[:6]
        w,x,y,z = o['root_quat']
        t = o['time'][0] - 1.
        if t <= .00001:
            self.angle = 2*(w*z+x*y)
            if t > -.01:
                self.plan(o)
        # Set the stick, accelerate for nine control ticks and then coast.
        a = STAND.copy()
        u = np.clip((t-.30)/.18,0.,1.)
        s = np.clip(t/.23,0.,1.)
        s = s*s*(3-2*s)
        h = np.clip(t/.22,0.,1.)
        h = h*h*(3-2*h)
        a[[4,10]] = .01+.075*o['root_linvel'][0]-.11542198*u
        a[[0,6]] = self.hip*u
        a[12] = .06958496*u+(self.yaw-.5*self.angle)*h
        a[14] = .05678273*s+.20670842*u
        a[29] -= .22531401*s
        a[29:36] += STROKE*u
        if abs(t-.48) < .001:
            a[[13,31,33]] += np.clip(self.correct(o),-.065,.065)
        if t >= .5-1e-5:
            a[43] = 1
            q = np.clip((t-.5)/recover,0.,1.)
            a[:43] = STAND[:43]+(a[:43]-STAND[:43])*(1-q)
            a[[4,10]] += q*(.075*o['root_linvel'][0]-.009+
                            kp*2*(w*y-x*z)+kd*o['root_angvel'][1])
            a[[4,10]] += extra*(1-q)
            a[[0,6]] += fall*(1-q)
            a[14] += shift*(1-q)
        return np.clip(a,self.low,self.high)

    # Fit local stick response around the nominal stroke. Iterate the
    # sliding-distance and guard-clearance equations in hip and waist angles.
    def plan(self,o):
        recovery, kp,kd,extra,fall,shift,bias,side,gap=self.params[:9]
        w,x,y,z=o['root_quat']
        roll=2*(w*x+y*z)-.000038
        yaw=2*(w*z+x*y)+.00047
        vx=o['root_linvel'][0]-.00701
        wy=o['root_angvel'][1]-.011303
        forward=1.46859+33.426*roll+.2124*yaw+7.29*vx-4.356*wy
        lateral=-.009844+47.455*roll-.2595*yaw-8.61*vx+5.454*wy
        spin=.0322+83.135*roll+.088*yaw+.1*vx+.1477*wy
        mu,curl,drift=o['ice_conditions']
        tx,ty=o['target_button']
        gx,gy=o['guard_pos'][:2]
        sx,sy=o['root_pos'][:2]+[.591,-.02]
        L=tx-sx
        speed=np.sqrt(2*mu*9.81*L)
        T=2*L/speed
        h=j=0.
        for _ in range(6):
            rot=spin-.841*h-.361*j+8.33*h*h+2.37*h*j+.47*j*j
            lateral_force=drift+curl/3*.6*np.tanh(rot/2)
            route=(gx-sx)/L
            along=1-np.sqrt(1-route)
            lateral_travel=-(1-along)**2*np.log(1-along)/2
            crossing=sy*(1-route)-lateral_force*T*T*lateral_travel
            target=0.
            if abs(crossing-gy)<gap:
                target=(gy+np.copysign(gap,crossing-gy)-crossing)/route
            vy=(ty+target-sy)*2/T-lateral_force*T/2+side
            vt=speed+bias-.5*vy**2/speed
            b=np.array([vt-forward-3.733*h*h+.318*h*j-1.674*j*j,
                        vy-lateral-1.181*h*h+1.144*h*j+5.033*j*j])
            h,j=np.linalg.solve([[-1.6805,-.5263],[-1.0076,3.36]],b)
        self.hip=-.32+np.clip(h,-.07,.075)
        self.yaw=-.065+np.clip(j,-.055,.055)
        self.goal=[vt,vy,target,rot]

    # One tick before release, predict the remaining velocity increment.
    # The measured response of waist roll, arm yaw and forearm roll includes
    # not only lateral impulse but the resulting curl over the slide.
    def correct(self,o):
        w,x,y,z=o['root_quat']
        pitch=2*(w*y-z*x)
        heading=2*(w*z+x*y)
        h=self.hip+.32
        j=self.yaw+.065
        v,u=o['stone_vel'][:2]
        r=o['stone_angvel'][2]
        advances=np.array([1,h,j,v,u,r,heading,pitch,h*h,h*j,j*j]) @ np.array([
            [.9097563,.5808356,.1512209],
            [-.959908,-.508471,-.25124],
            [1.122869,.801574,-.351039],
            [-.580079,-.46152,.04264],
            [-.423732,-.231222,.068993],
            [.48996,.33283,-.023084],
            [-.017212,.084287,.090864],
            [.182117,.3615,-.406515],
            [.118814,-.205453,2.77139],
            [-1.272514,-1.280468,1.08039],
            [-1.017704,-.875959,.571209]])
        vf,uf,rf=np.array([v,u,r])+advances
        mu,curl,drift=o['ice_conditions']
        sx,sy=o['stone_pos'][:2]+.04*(.25*np.array([v,u])+.75*np.array([vf,uf]))
        tx,ty=o['target_button']
        speed=np.sqrt(2*mu*9.81*(tx-sx))
        T=2*(tx-sx)/speed
        accel=drift+curl/3*.60*np.tanh(rf/2)
        vx=speed-.00016-.25*uf*uf/speed
        vy=(ty+self.goal[2]-sy)*2/T-accel*T/2
        gain,bx,by=self.params[9:12]
        influence=np.array([[.91,.155,.185],[.54,.353,-.138]])
        influence[1]+=curl*T*.05*np.array([-.312,6.06,-8.12])
        return gain*np.linalg.lstsq(influence,[vx-vf+bx,vy-uf+by],rcond=None)[0]
