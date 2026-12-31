import numpy as np, math
from olympics.sdk import AthletePolicy
P = [8.0, 0.09920474304278945, 0.5562090404022892, 0.7599145111499943, 0.3955428868897041, 0.25570823499376, -0.12570887102753728, 0.04887377391127531, -0.027639146309862528, -0.015226615502059884, 0.008002651676301056, 0.27117289552528906, 1.724423253182526, 0.09179387249018099, 1.3688065283013275, 0.025002604708348652, 0.6638859827324209, 0.04707121526541738, 0.005138149872504, 0.20283000870155404, 0.08485317519969879, 0.5027651541130169, -0.7090845847498699, 0.0016230654040763205, -0.5132359016322485, -0.038979549883605344, -0.014257772455739037, 0.09754089245896981, 0.5970768160245563, 1.1811305381249118, 0.21010884616087652, 1.9223679697882254, -0.1569650685551225, 0.019249241658562365, -0.06831539187664491, -0.15175083215183013, -0.010306982425258166, -0.003052332631212952, -0.037220876933949855, 0.036844764934698196, 0.0012310699898941003, -0.0007608253350564747]
BASE = [8.0, 0.09116400707781533, 0.5366534902484728, 0.7718712508765744, 0.3925903832021882, 0.26040423110124855, -0.12230750704230907, 0.04660199182216303, -0.04123867458179431, -0.017034139072657738, 0.005400678369829369, 0.29636250605842374, 1.72391643584779, 0.09083017487072488, 1.3534034377435704, 0.027407711755105972, 0.6463256645178352, 0.04985725333714856, 0.02223301812338533, 0.17820847383142194, 0.1346278555880085, 0.47515664203930846, -0.7798077136439971, 0.0014931873157584183, -0.706341242080366, -0.04378686551150589, -0.011952909932863777, 0.1044681166074564, 0.6698625877053276, 1.1936959366974644, 0.24737041294653575, 1.7505348870749724, -0.16339574093762757, 0.026794955042167196, -0.07102469264150031, -0.12785232971310811, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

TUNE = [-0.028250985701634257, -0.04811832762867206, 0.04243824624301563, 0.00964776508972881, 0.015496075822993713, -0.21081025385111124, -0.023576264604508318, 0.1598435069235584, -0.02472088124039887, -0.12319480664068862, -0.05207193029994665, -0.019374981948820934, -0.0037899268677950198, 0.08403806139677646, 0.1037154425289525, -0.09372403867016377, 0.03852967687907419, 0.0260165722591757, 0.07481246025483128, -0.028759224907739564, 0.5690375859542909, 0.35621035213394797, -1.058795454372248, -0.03550784907832139, -0.014065683353893108, 0.6540799142860282, 0.029378380255736962, -0.05157844400536825, 0.03536347146883426, -0.1924282439830486, 0.0017989753921527317, 0.09801314075971518, -0.1337510246933655, -0.1359719901504136, 0.0064803958794249356, -0.13808007630354244, -0.1563657603428563, 0.002394043626744804, -0.04891764111943798, -0.009483654511154998, 0.025566752365468355, 0.04098853987200369, 0.03328752642562479, -0.121469244053093, 0.021370528268421708, -0.25491017512726805, 63.83598812514847, 0.06798602816221629, 0.14394336918422798, 0.525917783711923, 0.5169665378164676, 0.3852193805094104, 0.191910280588245, -0.046481157548012575, 0.03441147332548541, 0.09321878559698862, -0.009810677577780272, -0.028394075244551228, 0.9591286868278983]

class SubmittedPolicy(AthletePolicy):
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
        self.jump = -100
        self.bar = 4.0
        self.speed = 0.0
        self.v = np.zeros(3)

    def act(self, o):
        # Gradual transition from the launch gait to cruise.
        blend = min(1.0, max(0.0, (self.n - 65) / 75.0))
        N, A, phase, L, bend, coupling, lag, bias, lean, ank, arm, armph, kp, kd, kr, dr, ky, dy, gv, gy, cy, ramp, ankp, ankd, ankr, ard, hr, ankb, fp, fr, turn, vgoal, vfb, vA, va, vc, ys, yc, aa, ab, hs, hc = [a + blend * (b - a) for a, b in zip(BASE, P)]
        a = np.zeros(43)
        a[[15, 16, 18, 23, 29, 30, 32, 37]] = [0.2, 0.2, 1.28, 1, 0.2, -0.2, 1.28, -1]
        if o['gun_fired'][0]:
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
            # Gate the jump on support phase. Both legs flex to clear the rail.
            params=[-0.18861208417495035, 0.17925420759065866, 0.21442610038981366, 0.430883477802304, 4.077757895467764, 9.113122634195049, 2.4805905717846977, 1.5274086953774388, -0.5124676937278625, 0.5141889561972605, 0.06328008635964982, 1.075767658885465, 0.1032580487354108, 0.17873536263434409, -0.13647136125197137, -0.2579341034363423, 0.049075065131316105, 0.16, 0.25, 0.2, 0.0]
            jump_params=params[:17]
            amplitude,slow,posture,margin=params[17:]
            gates = TUNE
            threshold,repeats,post_speed,post_turn = gates[25:29]
            if self.bar<=18 and self.n%8==4 and self.bar-o['root_pos'][0] < threshold:
                d=self.bar-o['root_pos'][0]
                orient=1 if self.n%16==12 else -1
                alignment = abs(p-.143)+.32*abs(orient*h+.104)+.28*abs(r)+.12*abs(vy)+.07*abs(Y)
                if self.bar==4. or (repeats>0 and abs(d-.51)<repeats and abs(Y)<.31 and alignment<gates[47]):
                    self.jump=self.n+4
                self.bar+=3.5
            j=self.n-self.jump
            if -4<=j<23:
                pre,ph,pk,pa,f0,f1,tk,th,lh,lk,la,rx,waist,roll1,roll2,brake,turn2=jump_params
                ready=max(0,min(1,(j+5)/2,(1-j)/2))
                push=max(0,min(1,(j+1)/1.5,(f0+1-j)/1.5))
                f=max(0,min(1,(j-f0+1)/3,(f1+4-j)/4))
                land=max(0,min(1,(j-f1)/4,(20-j)/5))
                lock=max(0,min(1,(j-1)/2,(18-j)/4))
                for idx in [0,6]:
                    a[idx]+=ready*pre+push*ph
                    a[idx+3]-=push*pk
                    a[idx+4]+=push*pa
                    a[idx]=a[idx]*(1-f-land)-th*f+lh*land
                    a[idx+3]=a[idx+3]*(1-f-land)+tk*f+lk*land
                    a[idx+4]=a[idx+4]*(1-f-land)-.86*f+la*land
                    a[idx+1]*=1-lock*rx
                    a[idx+2]*=1-lock*rx
                    a[idx+5]*=1-lock*rx
                support=6 if self.jump%16==0 else 0
                sign=1 if support==6 else -1
                a[support+1]+=sign*(ready*roll1+push*roll2)
                a[14]+=waist*f
                # Preload the support hip before the foot strikes.
                # Reflect the lateral state for opposite-leg jumps.
                if j == -4:
                    self.lat = max(-1.5,min(1.5,(sign*wz+1.20)*1.45))
                    self.fwd = max(-1.5,min(1.5,(p-.143)*28 + wy*.7))
                    self.side = max(-1.5,min(1.5,(sign*r+.012)*24 + (sign*wx-.24)*.95))
                if j <= 3:
                    for k,ch in enumerate((0,1,2,4,5)):
                        g,h1,h2,h3 = gates[k*4:k*4+4]
                        change = g + h1*self.lat + h2*self.fwd + h3*self.side
                        a[support+ch] += (sign if ch in (1,2,5) else 1)*change*(ready+.50*push)
                if j == 12:
                    self.landing = (p-.135, r, h-.05*sign, wy+3.5, wx+.60*sign)
                if 12 <= j <= 18:
                    pe,re,he,ve,we = self.landing
                    place = max(0., min(1., (18-j)/3))
                    kx,ky,kz,dx,dr = gates[20:25]
                    for off in (0,6):
                        a[off] -= place*(kx*pe+dx*ve)
                        a[off+1] -= place*(ky*re+dr*we)
                        a[off+2] -= place*kz*he
                settle=max(0,min(1,(j-13)/3,(23-j)/4))
                for off in [0,6]:
                    a[off]+=brake*settle
                    a[off+2]+=turn2*settle*sign

            if self.jump > 0 and j>=16:
                # After landing, use lateral velocity and projected foot placement
                # to bring the center of mass back over the support polygon.
                turn_v,side_v,side_y,side_r,yaw_s,yaw_d,speed_d,lean_d,hip_d,push_d,spread,heel,roll_d,yaw_y,turn_s,arm_d,phase_d,span = gates[29:47]
                recovery=max(0.,min(1.,(j-15)/6,(span+16-j)/16))
                for i,sign in enumerate([1,-1]):
                    q=math.pi*(self.n/N+i)+phase+phase_d
                    support_w=.5-.5*math.sin(q)
                    swing_w=1-support_w
                    a[6*i+1]+=recovery*((side_v*vy+side_y*Y-side_r*r+turn_v*h)*swing_w+spread*sign+roll_d*wx*support_w)
                    a[6*i+2]+=recovery*((yaw_s*support_w-turn_s*swing_w)*h+yaw_d*wz+yaw_y*Y)
                    a[6*i]+=recovery*((speed_d*(2.1-vx)-lean_d*(p-.12))*swing_w+hip_d)
                    a[6*i+4]+=recovery*(push_d*(vx-2.1)+heel*support_w)
                    a[15+14*i]+=recovery*arm_d*math.cos(q)
            if j>=23 and self.n>=165:
                # For a bar approached off phase, bring the lead leg forward
                # and shorten its lever arm by flexing the knee on swing.
                align,boost,hip_ratio,pitch_ratio,advance,delay,tilt,brake_v,stiff,yaw_damp,center,span2 = gates[47:]
                bar=min((4.,7.5,11.,14.5,18.),key=lambda x:abs(x-o['root_pos'][0]))
                gap=bar-o['root_pos'][0]
                impact=max(0.,min(1.,(.35-gap)/.22,(gap+span2)/.24))
                for i,foot in enumerate(('left_foot_pos','right_foot_pos')):
                    q=math.pi*(self.n/N+i)+phase
                    reach=bar-o[foot][0]
                    weight=max(0.,min(1.,(advance-reach)/.18,(reach+delay)/.16))
                    lift=weight*max(0.,math.sin(q+lag))**.6
                    a[i*6+3]+=boost*lift
                    a[i*6]-=hip_ratio*boost*lift
                    a[i*6+4]-=pitch_ratio*boost*lift
                    a[i*6]+=impact*(tilt*(p-.12)+brake_v*(vx-2.2))
                    a[i*6+1]+=impact*(stiff*vy+center*Y)
                    a[i*6+2]+=impact*yaw_damp*h
            if j>=23:
                rail=min((4.,7.5,11.,14.5,18.),key=lambda x:abs(x-o['root_pos'][0]))
                distance=rail-o['root_pos'][0]
                lift=max(0,min(1,(.37-distance)/.20,(distance+.31)/.18))
                for i in [0,1]:
                    q=math.pi*(self.n/N+i)+phase
                    extra=amplitude*lift*max(0,math.sin(q+lag))**.65
                    a[i*6]-=.43*extra
                    if self.n>=165:
                        a[i*6]-=post_speed*(self.speed-2.18)+slow*max(0,self.speed-2.25)+posture*max(0,p-.145)*max(0,math.sin(q))
                    if self.n>=165: a[i*6+2]-=post_turn*h
                    a[i*6+3]+=extra
                    a[i*6+4]-=.57*extra
        return np.clip(a, self.lo, self.hi)
