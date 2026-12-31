import numpy as np, math
from olympics.sdk import AthletePolicy
SwimParams=[4.022012919909477, 0.16036141930228776, -0.3412696732229625, 0.23984199443570747, -0.4218489424399383, 0.23486895023482673, -0.17310344375974634, 1.9919451714242475, 0.43379158821383285, 0.8179346322181256, 1.3422936224805508, 1.2631478739426816, -1.7878077383578117, 1.2708170811555504, 1.2307498759330293, -1.0361414166938052, -0.09653549539507507, 1.7109106398083458, -0.4733829303989715, -0.65, -1.6, -1.12, -1.0, 0.12154371736174976, 0.361992254756005, 0.008355126076349001, 0.14056036089024282, -0.040835127767899694, -0.0661909294844654, -0.3095267445711574, 0.5269893522598911, -0.6878245663506674, 0.7549912869777305, 0.07278212881343459, 0.04363165377038848, 0.679338359237022, 0.3994706199313803, -0.3832655596829716]
END=[1.25,2.61,.52,1.83,0.,.4,.18]
class Swim(AthletePolicy):
    name='Tide'
    def reset(self,m):
        self.lo,self.hi=m['action_low'],m['action_high']
        self.yaw=0.
    def act(self,o):
        hz,hip,bend,knee,kph,ank,wp,f,p,pa,r,ra,rph,e,ea,eph,yaw,ya,yph,ky,kh,kr,ks,*fine=getattr(self,'p',SwimParams)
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
            a[14]+=v*(arch-a[14])
            for b,s in [(15,1),(29,-1)]:
                a[b:b+4]+=v*(np.array([shoulder,s*spread,0.,elbow])-a[b:b+4])
        return np.clip(a,self.lo,self.hi)

import math
import numpy as np
from olympics.sdk import AthletePolicy
CycleParams=[1.2201682506199778, 1.068554851932079, 2.2367090104465435, 2.192954528514842, 0.4291892222476932, 28.878399168820934, 9.081505920687592, 4.330135280818038, 9.539000286277155, 5.024001873717563, 0.43035295652824834, 0.11283802366789907, 3.707610043827233, 1.0714865196463936, 0.3367201095339922, 0.5, 0.5775752825949211, 0.15115464776864793, 0.22707973288905609, 0.27236474726016, 0.16881950081024846, 0.8896228264559318, 0.04947967649146073, 0.11158246816699513, -0.006144134294028944, 10.658352266796122, 0.0]
class Cycle(AthletePolicy):
    name='Track rider'
    def reset(self,m):
        self.lo,self.hi=m['action_low'],m['action_high']
        self.base=np.zeros(43)
        self.base[[23,37,14,15,29,16,30,18,32]]=[1.04,-1.04,.1,-.49,-.49,.106,-.106,.247,.247]
        self.rate=0.
    def act(self,o):
        lead,hip,knee,ankle,bias,kp,kd,ky,kh,v0,sm,cap,wr,diff,wgt,wp,hl,kl,rk,rd,ry,rh,rw,ds,dv,top,brake=getattr(self,'p',CycleParams)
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

import numpy as np, math
from olympics.sdk import AthletePolicy
RunParams = [8.0, 0.09920474304278945, 0.5562090404022892, 0.7599145111499943, 0.3955428868897041, 0.25570823499376, -0.12570887102753728, 0.04989000433292903, -0.03360711783625649, -0.023583088067914988, 0.008002651676301056, 0.27117289552528906, 1.7240586805701665, 0.09106863127550836, 1.4849717744251054, 0.017094828769782924, 0.6754585532873374, 0.055743706716823826, -0.003718772330625249, 0.21786547046188184, 0.03240470622246218, 0.5027651541130169, -0.7369859537362433, 0.0016230654040763205, -0.5154302982573031, -0.038979549883605344, -0.006289287158200445, 0.09754089245896981, 0.6248151184452605, 1.1855845079764054, 0.18209079786205865, 1.9718958909634696, -0.15425210152004568, 0.019249241658562365, -0.06831539187664491, -0.16758186861795277, -0.010306982425258166, -0.003052332631212952, -0.037220876933949855, 0.036844764934698196, 0.0012310699898941003, -0.0007608253350564747]
BASE = [8.0, 0.09116400707781533, 0.5366534902484728, 0.7718712508765744, 0.3925903832021882, 0.26040423110124855, -0.12230750704230907, 0.04660199182216303, -0.04123867458179431, -0.017034139072657738, 0.005400678369829369, 0.29636250605842374, 1.72391643584779, 0.09083017487072488, 1.3534034377435704, 0.027407711755105972, 0.6463256645178352, 0.04985725333714856, 0.02223301812338533, 0.17820847383142194, 0.1346278555880085, 0.47515664203930846, -0.7798077136439971, 0.0014931873157584183, -0.706341242080366, -0.04378686551150589, -0.011952909932863777, 0.1044681166074564, 0.6698625877053276, 1.1936959366974644, 0.24737041294653575, 1.7505348870749724, -0.16339574093762757, 0.026794955042167196, -0.07102469264150031, -0.12785232971310811, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

class Run(AthletePolicy):
    """Alternating leg oscillator with stance, foot placement and speed feedback."""
    name = 'Alternating stride' 

    def reset(self, meta):
        assert meta['action_dim'] == 43
        for i, s in enumerate(['left', 'right']):
            assert meta['actuator_names'][6 * i:6 * i + 6] == [s + '_' + j + '_joint' for j in ('hip_pitch', 'hip_roll', 'hip_yaw', 'knee', 'ankle_pitch', 'ankle_roll')]
            assert meta['actuator_names'][15 + i * 14] == s + '_shoulder_pitch_joint'
        assert meta['actuator_names'][14] == 'waist_pitch_joint'
        for i, side in enumerate(('left', 'right')):
            offset = 15 + 14 * i
            for j, suffix in [(1, 'shoulder_roll'), (3, 'elbow'), (8, 'hand_thumb_1')]:
                assert meta['actuator_names'][offset+j] == side + '_' + suffix + '_joint'
        self.lo, self.hi = (meta['action_low'], meta['action_high'])
        self.n = 0
        self.speed = 0.0
        self.v = np.zeros(3)

    def act(self, o):
        # Gradual transition from the launch gait to cruise.
        blend = min(1.0, max(0.0, (self.n - 65) / 75.0))
        N, A, phase, L, bend, coupling, lag, bias, lean, ank, arm, armph, kp, kd, kr, dr, ky, dy, gv, gy, cy, ramp, ankp, ankd, ankr, ard, hr, ankb, fp, fr, turn, vgoal, vfb, vA, va, vc, ys, yc, aa, ab, hs, hc = [a + blend * (b - a) for a, b in zip(BASE, RunParams)]
        a = np.zeros(43)
        a[[15, 16, 18, 23, 29, 30, 32, 37]] = [0.2, 0.2, 1.28, 1, 0.2, -0.2, 1.28, -1]
        if o['stage_time'][0]>0.0:
            self.n += 1
            w, x, y, z = o['root_quat']
            r, p, h = (2 * x, 2 * y, 2 * z)
            wx, wy, wz = o['root_angvel']
            # Fast filter for placement and slower loop for speed regulation.
            self.v += 0.25 * (o['root_linvel'] - self.v)
            vx, vy, _ = self.v
            Y = o['root_pos'][1]
            self.speed += 0.11 * (vx - self.speed)
            err = max(-0.4, min(0.85, self.speed - vgoal))
            t = self.n * 0.02
            u = min(1, t / ramp)
            b = min(1, t / 0.16)
            a[14] = lean * b
            for i, sign in enumerate([1, -1]):
                q = math.pi * (self.n / N + i) + phase
                sw = math.sin(q)
                lift = max(0, math.sin(q + lag))
                knee = b * (bend + L * lift)
                # Phase weight shifts control between support and swing.
                stance = 0.5 - 0.5 * sw
                hip = -knee * coupling + A * u * math.cos(q) + (bias + vfb * err) * u + vA * err * u * math.cos(q)
                roll = -sign * hr * b
                # Support corrects attitude. Swing corrects placement and lane error.
                hp = hip + u * (hs * math.sin(q * 2) + hc * math.cos(q * 2)) + (kp * p + kd * wy) * stance + (gv * (1.1 * u - vx) - fp * p) * (1 - stance)
                rr = roll + (kr * r + dr * wx) * stance + (gy * vy + cy * Y + vc * h - fr * r) * (1 - stance)
                a[6 * i:6 * i + 6] = [hp, rr, (ky * stance - turn * (1 - stance)) * h + dy * wz + u * (ys * sw + yc * math.cos(q)), knee, -hip - knee + (ank + va * err) * u + ankb * (vx - 0.7 * u) + ankp * p + ankd * wy + u * (aa * sw + ab * math.cos(q)), -roll + ankr * r + ard * wx]
                a[15 + i * 14] = 0.2 - arm * u * math.cos(q + armph)
        return np.clip(a, self.lo, self.hi)


class SubmittedPolicy(AthletePolicy):
    name="Relay"
    def reset(self,meta):
        self.legs=Swim(),Cycle(),Run()
        for leg in self.legs:leg.reset(meta)
    def act(self,o):
        return self.legs[int(np.argmax(o['stage']))].act(o)
