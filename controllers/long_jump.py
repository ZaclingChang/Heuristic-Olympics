"""Symmetric standing long jump. Angles are absolute actuator targets."""
import numpy as np
from olympics.sdk import AthletePolicy

# time, hip pitch, knee, ankle pitch, waist pitch, shoulder pitch, elbow
P = [
    [0.0, 0.0, 0.0, 0.0, 0.0, 0.2, 1.28],
    [0.04, 0.0, 0.0, 0.0, 0.0, 0.2, 1.28],
    [0.4320529801549751, -1.3541543393054725, 1.4513108874842848, -0.9790985443546897, 0.8540139811900439, 0.957064963577122, 1.03647179698349],
    [0.5603330648004403, -1.1639012772319823, 2.263578197547802, -0.7467114455618461, 0.4727375014097524, 0.2197886258851051, 0.8449897970097336],
    [0.6043457036298012, 1.1816090523625427, 0.45528995727685495, 0.6517659452965521, -0.23645172030870878, -2.370796753429492, 1.5059374758794215],
    [0.6349887250970099, 0.5832994507818561, -0.702346612780462, -0.06935838378864587, 0.2625808060391205, -1.8386607176100433, 1.1122323331459019],
    [0.8566030673115735, -0.8530458643204728, 1.250931770122921, 0.5476231539606522, -0.5722703071494358, -2.164288217655712, -0.22492687165946562],
    [1.1170103704389918, -0.12925787197790073, 1.9594765911854215, 1.4230060266636357, 0.0714484498160089, -0.9511692052772168, 1.0313281045308043],
    [1.3046332972964223, -0.9549940447269814, 0.7997448153808223, -0.23850005116792325, 0.739219363543254, 0.2017984562883783, 1.1547186072181292],
    [1.5670813442623188, -1.3585727209060219, 2.2623175563777114, -0.6395494119919526, 0.36362960295765545, -0.83547221750697, 0.2895265274501638],
    [1.6247721353269389, -1.81674521946679, 2.5504863073151065, -1.3819800759660974, -0.47778139287690824, -1.163985094946862, 0.973474051883159],
]


class SubmittedPolicy(AthletePolicy):
    name = "G1 standing jump"

    def reset(self, meta):
        legs = ["hip_pitch", "hip_roll", "hip_yaw", "knee", "ankle_pitch", "ankle_roll"]
        arms = ["shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow",
                "wrist_roll", "wrist_pitch", "wrist_yaw", "hand_thumb_0",
                "hand_thumb_1", "hand_thumb_2"]
        fingers = ["hand_middle_0", "hand_middle_1", "hand_index_0", "hand_index_1"]
        seq = [side + s for side in ("left_", "right_") for s in legs]
        seq += ["waist_yaw", "waist_roll", "waist_pitch"]
        seq += ["left_" + s for s in arms + fingers]
        seq += ["right_" + s for s in arms + fingers[2:] + fingers[:2]]
        if meta["action_dim"] != 43 or list(meta["actuator_names"]) != [s + "_joint" for s in seq]:
            raise ValueError("Unexpected actuator layout")
        self.dt = meta["control_dt"]
        t = np.arange(280) * self.dt
        p = np.asarray(P)
        actions = np.zeros((len(t), 43))
        actions[:, [16, 30, 23, 37]] = [.23, -.23, 1.04, -1.04]
        # Interpolate before clipping so all scheduled movements share a time base.
        for j, indices in enumerate(([0, 6], [3, 9], [4, 10], [14], [15, 29], [18, 32])):
            actions[:, indices] = np.interp(t, p[:, 0], p[:, j + 1])[:, None]
        self.actions = np.clip(actions, meta["action_low"], meta["action_high"])

    def act(self, obs):
        return self.actions[round(obs["time"][0] / self.dt)].copy()

# Appended to base.py at export. Six sagittal channels, two feedback stages.
BaseJump = SubmittedPolicy
X = [-0.035631703359320116, -0.11645162945350274, 0.13663611947986293, 0.23883671625284533, -1.3968379815526346, 2.3193967345607045, -0.5936781538705298, 0.47515006343688415, -0.2454911317888815, -1.7213286746292027, 2.4780472921293795, -0.9042402686283341, -0.1449342934820809, -1.1599202691065806, -0.6539752701802322, 0.8478885403642281, -0.45446630690081957, 0.03487512225381349, 0.3147836810048524, 0.1556763152357927, 0.33, 0.3972944326000523, 0.028407907525719242, 0.19470333587848787, -0.039215939698892546, 1.011612217462482, 0.325269308250288, 0.0015781564049699888, -0.06114429976186404]
class Jump(BaseJump):
    name = 'G1 jump and recover'
    def reset(self,meta):
        super().reset(meta)
        self.lo,self.hi=meta['action_low'],meta['action_high']
        self.x=np.asarray(getattr(self,'params',X))
        self.ready=False
    def act(self,obs):
        k=round(obs['time'][0]/self.dt)
        if k<60:return self.actions[k].copy()
        x=self.x
        q=obs['root_quat']
        pitch=2*np.arctan2(q[2],q[0])
        if not self.ready:
            self.ready=True
            err=np.clip(pitch+.28,-.24,.24)
            h=np.clip(obs['root_pos'][2]-1.16,-.11,.11)
            self.shift=np.clip(x[24]*err+0.32*h+0.07*(obs["root_linvel"][2]+.59),-.065,.065)
            a=np.array(P[8][1:6])+[x[0]+x[26]*err,x[1],x[2],x[3],0.]
            points=np.array([P[7][1:6],a,x[4:9],x[9:14],x[14:19],[-.28,.53,-.26,.05,-.35]])
            times=[P[7][0],P[8][0],1.52,1.52+x[19],1.52+x[19]+x[20],2.29]
            ts=np.arange(60,280)*self.dt-self.shift
            for col,idx in enumerate(([0,6],[3,9],[4,10],[14],[15,29])):
                self.actions[60:,idx]=np.interp(ts,times,points[:,col])[:,None]
        a=self.actions[k].copy()
        if k*self.dt-self.shift>=1.5:
            g=np.clip((k*self.dt-self.shift-1.50)/.17,0,1)
            v=obs['root_angvel'][1]
            y=np.clip(g*(x[21]*pitch+x[22]*v),-.32,.32)
            a[[4,10]]+=y
            a[[0,6]]+=np.clip(g*(x[23]*pitch+x[27]*v),-.4,.4)
        return np.clip(a,self.lo,self.hi)

# Correct excessive forward angular momentum with a reach, a brace, and a squat.
C = [0.1595872493030119, -0.07598581940562955, -0.06273675089667419, -0.2959548523714705, 0.32866448375807145, -0.3340284531180797, -0.43567723059696073, 0.012214850034903356, -0.3655431322620375, -0.3829416797669817, -0.2125164307456931, 0.3494608621254337, 0.4083272981138143, -0.1005603416526822, -0.5096713947111305, -0.4354034234910736, 0.17924447902518978, 0.024827071504664393, 0.16595030939480968, 0.10662868298155269, 0.08131588294639404, 0.048564144141450105, -0.22650914387651389, 0.3130659994260716]
class Reach(Jump):
    name='Standing jump, momentum-dependent leg extension'
    def reset(self,meta):
        super().reset(meta)
        self.param=np.array(C)
    def act(self,obs):
        k=round(obs['time'][0]/self.dt)
        a=super().act(obs)
        if k==60:
            q=obs['root_quat']
            pitch=2*np.arctan2(q[2],q[0])
            x=self.param
            excess=(pitch+x[23]+x[20]*(obs['root_angvel'][1]+.95)
                    +x[21]*(obs['root_linvel'][0]-2.)+x[22]*(obs['root_pos'][2]-1.17))
            self.mix=np.clip(excess/.12,0.,1.4)
            phase=np.arange(60,100)-self.shift/self.dt
            keys=np.array([59,64,70,76,84,97])
            correction=x[:20].reshape(4,5)
            self.delta=np.array([np.interp(phase,keys,np.r_[0.,q,0.]) for q in correction.T]).T
        if 60<=k<100:
            h,b,p,w,s=self.mix*self.delta[k-60]
            a[[0,6]]+=h
            a[[3,9]]+=b
            a[[4,10]]+=p
            a[14]+=w
            a[[15,29]]+=s
        return np.clip(a,self.lo,self.hi)

class SubmittedPolicy(Reach):
    def act(self,obs):
        a=super().act(obs)
        k=round(obs['time'][0]/self.dt)
        if k>=68:
            # Raise the hands around the instant of maximum compression.
            t=k-self.shift/self.dt
            w=np.clip(min((t-68)/6,(91-t)/9),0,1)
            a[[16,30]]+=w*np.array([0.0,-0.0])
            a[[15,29]]+=w*0.0
            a[[18,32]]+=w*-0.5
        return np.clip(a,self.lo,self.hi)
