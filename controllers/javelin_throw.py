"""Standing overarm G1 javelin throw. All timing is in 20 ms control frames."""
import numpy as np
from olympics.sdk import AthletePolicy

PARAMS = [-1.2891631755411324, -1.8790346602470542, -2.379691188766117, -0.3155760498085435, -1.5740177395618913, -1.4416224721136224, -0.13797166813474857, -0.6472577932971635, -0.14803997976923067, 5.0, 0.7030409060516652, 0.10732602413220128, 0.024370363216234776, 3.0, -0.18953928629691139, -2.0, -0.07607345757870278, 0.32598748769564734, 0.010126143621159203, -1.9104022806063399, -1.535529899098809, 1.0, 0.75]


class SubmittedPolicy(AthletePolicy):
    name = "Whip"
    boost = [
        0.12588539619734895, 0.045742290882827365, 0.06818352412834523, -0.08970203123373882,
        -0.01698302088783524, 0.09709407962349738, -0.07473084843957323, 0.04824550527180226,
        0.0837621188471186, -0.018617418024765735, -0.04417570353677403, -0.033911588889590706,
        -0.026681153729240497, 0.08049230347614934, -0.15184492869081004, -0.053300749006780036,
        0.596121433184474, 0.02384628389156146, 0.04887330174931647, -0.03659722859599702,
        0.42829121624075295, -0.17383617040734703, -0.35448070687386435, 0.016738827783918206,
        -0.020449661428682552, -0.0018023357162919131, 0.8967372284961437, -0.4423049304768606,
        0.1283407677322607, -0.1974813701971462, 0.24931814443423542, 0.5836979805537498,
        0.05979996345692804, -0.7717004575309756, 0.01735794727839366, -0.08957295598698531,
        -0.12274022325212287, -0.15481176532203425, -0.033627822220570404, 0.135358077638895,
        -0.03722400228765481, 0.25664775617429464, -0.3766994727306847, -0.11186907271828249,
        -0.0003200194858135289, 0.15792603143374592, 0.41472263971877177, -0.2379313016557547,
        -0.15525959619994034, 0.6670064921509218, -0.25618976431458046, 0.6326763472849462,
        0.19384681385832864, -0.03389815666667686, -0.062091593270941006, -0.6228654078055841,
        -0.09424295165149937, 0.027325993162022204, -0.0953460802130992, -0.13119449718320478,
        0.002444145952325019, -1.8472382577546312e-05, 0.006806027784656533, -0.0515138501508989,
        -0.05062738919599595, 0.06534630907948953, 0.11108892723016763, 0.10621723531716243,
        0.10032750603372013, -0.019006888856449407, 0.06560209153647076, 0.0111684617919059,
        -0.047262863458137024, -0.07573410536139405,
    ]

    def reset(self, meta):
        self.low = meta["action_low"]
        self.high = meta["action_high"]
        self.frame = 0
        self.ready = np.zeros(44)
        self.ready[[15, 16, 18, 23, 29, 30, 32, 37]] = (
            .2, .2, 1.3, 1.04, .2, -.2, 1.3, -1.04
        )

    def act(self, obs):
        (pitch, roll, yaw, elbow, twist, wrist, drive_pitch, drive_yaw,
         brake, release, gain, lean, shift, brake_at, windup, turn_at,
         turn, bend, drive_elbow, drive_roll, drive_twist, grip, follow) = PARAMS
        i = self.frame - 65
        self.frame += 1
        a = self.ready.copy()

        def ramp(start, end):
            s = max(0, min(1, (i-start)/(end-start)))
            return s*s*(3-2*s)

        # Raise laterally, then draw the javelin back over the shoulder.
        u = ramp(-65, -43)
        s = ramp(-43, -12)
        a[29:35] += u*(np.array([0, roll, 0, 1.5, .12, .07])-a[29:35])
        a[29:35] += s*(np.array([pitch, roll, yaw, elbow, twist, wrist])-a[29:35])
        a[33] -= .54*np.sin(np.pi*s)
        a[34] += .85*np.sin(np.pi*s)
        a[15] -= .9*u
        a[16] += .32*u
        a[14] = lean*s
        a[12] = windup*s

        # Lead with the torso. Extend the arm and check the wrist before release.
        if i >= turn_at:
            a[12], a[14] = turn, bend
        if i >= 0:
            a[[29, 31, 32, 30, 33]] = drive_pitch, drive_yaw, drive_elbow, drive_roll, drive_twist
            if i >= brake_at:
                a[34] = brake
            if i >= release:
                a[43] = 1
                a[34] = follow
                a[29] = min(drive_pitch, .1)
                a[31] = max(drive_yaw, -.7)
                q = 1-ramp(release, release+35)
                a[:43] = self.ready[:43]+q*(a[:43]-self.ready[:43])
        a[39:43] = grip*np.array([.65, .8, .65, .8])*u*(1-ramp(release-1, release+2))

        # Keep the pelvis over the feet throughout the throw and recovery.
        x = obs["root_pos"][0]-.5*(obs["left_foot_pos"][0]+obs["right_foot_pos"][0])
        feedback = gain*(x+.105*obs["root_linvel"][0])
        a[[4, 10]] = np.clip(feedback-shift*s*(1-ramp(release, release+16)), -.1, .1)
        # Short preparatory countermovement, accelerating stroke and wrist stop.
        lead, drive, snap = np.asarray(self.boost[:39]).reshape(3, 13)
        if -10 <= i < release:
            if i < 0:
                pulse = lead * ramp(-10, -4)
            elif i < 3:
                pulse = drive
            else:
                pulse = snap
            a[[12, 13, 14, 29, 30, 31, 32, 33, 34, 35]] += pulse[:10]
            a[[0, 6]] += pulse[10]
            a[[3, 9]] += pulse[11]
            a[[4, 10]] += pulse[12]
            # Preload the thorax and elbow. Swing the free arm in opposition.
            if -4 <= i < 0:
                a[[12, 13, 14, 29, 30, 31, 32, 33, 34, 35]] += self.boost[39:49]
            if -2 <= i <= 4:
                a[[15, 16, 18]] += self.boost[49:52]
            if 1 <= i <= 3:
                a[[12, 14, 29, 32]] += self.boost[52:56]
        if i >= release:
            # Check the torso rotation, then re-center the pelvis over both feet.
            catch, settle = np.asarray(self.boost[56:]).reshape(2, 9)
            u = ramp(release+3, release+10)
            correction = ((1-u)*catch + u*settle)*(1-ramp(release+11, release+22))
            a[:6] += correction[:6]
            a[6:12] += correction[:6]
            a[12:15] += correction[6:]
        return np.clip(a, self.low, self.high)
