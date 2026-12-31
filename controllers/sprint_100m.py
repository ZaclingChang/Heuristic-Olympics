import numpy as np, math
from olympics.sdk import AthletePolicy
P = [8.0, 0.10309067742177243, 0.539029998926019, 0.7610043683849782, 0.37802099416904356, 0.2407436941401584, -0.025671154572654915, 0.04636423702872528, -0.019411843964173007, -0.01313595389808865, 0.02927218123908736, 0.09403838520645542, 1.7028624020471856, 0.0916810793585272, 1.4338522691303155, 0.023880461247663423, 0.6746124615197019, 0.044507050914664364, 0.0035787230208398414, 0.17602572756887938, 0.05431959225198004, 0.5027651541130169, -0.7193561777628936, 0.001942926916230673, -0.4764001293751872, -0.035627520358655, -0.01488794586802286, 0.09202530698741955, 0.5472044706625013, 1.189425693605734, 0.22705649257360574, 2.045338532446742, -0.15070228482286727, 0.012456286543124397, -0.08994618830623163, -0.2086374505498522, -0.010507318628519542, -0.008726073604197315, -0.08397464467308506, 0.09533920985389366, -0.013871515338315066, 0.00207141150205807]
BASE = [8.0, 0.0791472751560977, 0.5863667389557237, 0.7392014782492543, 0.38673245437485865, 0.2896317383512996, -0.06820235138438988, 0.07609781133720035, 0.004752755256185379, -0.01925358616963563, -0.06887720889790044, 0.3473343316245675, 1.6562222400073747, 0.09133598585108121, 1.2918904783923535, 0.02611975215302229, 0.7399300963893896, 0.05063875007297702, 0.015403178270760905, 0.18140151009145958, 0.17700539411382027, 0.4348712587085237, -0.744715748576012, -0.002535875702391807, -0.7709369714367306, -0.04249427138068675, -0.003718122627862963, 0.10429084822302587, 0.6497500231402066, 1.1758574591006203, 0.18619431413314463, 1.7251745968103294, -0.20450146859262014, 0.04580989287125274, -0.053471797417760474, -0.25422714064793334, -0.020297022447933688, -0.022230398202795924, -0.00515363334854658, 0.10757528909802909, -0.005008330096943567, 0.006649506239999296]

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
        self.speed = 0.0
        self.v = np.zeros(3)

    def act(self, o):
        # Gradual transition from the launch gait to cruise.
        blend = min(1.0, max(0.0, (self.n - RAMP[0]) / RAMP[1]))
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
            self.speed += (0.11 + blend * (EXTRA[0] - 0.11)) * (vx - self.speed)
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
RAMP = [41.74411552319722, 79.31155942493541]
EXTRA = [0.07812081800851288]
