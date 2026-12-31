import numpy as np, math
from olympics.sdk import AthletePolicy
P = [8.0, 0.10309067742177243, 0.539029998926019, 0.7610043683849782, 0.37802099416904356, 0.2407436941401584, -0.025671154572654918, 0.04636423702872528, -0.019411843964173007, -0.01313595389808865, 0.029272181239087362, 0.09403838520645544, 1.7028624020471859, 0.0916810793585272, 1.4338522691303155, 0.023880461247663423, 0.6746124615197019, 0.044507050914664364, 0.0035787230208398414, 0.17602572756887938, 0.054319592251980034, 0.5027651541130169, -0.7193561777628936, 0.0019429269162306727, -0.4764001293751872, -0.035627520358655, -0.01488794586802286, 0.09202530698741955, 0.5472044706625013, 1.189425693605734, 0.22705649257360577, 2.045338532446742, -0.15070228482286727, 0.012456286543124397, -0.08994618830623163, -0.2086374505498522, -0.010507318628519542, -0.008726073604197315, -0.08397464467308505, 0.09533920985389366, -0.013871515338315066, 0.00207141150205807]
BASE = [8.0, 0.09116400707781533, 0.5366534902484728, 0.7718712508765744, 0.3925903832021882, 0.26040423110124855, -0.12230750704230907, 0.04660199182216303, -0.04123867458179431, -0.017034139072657738, 0.005400678369829369, 0.29636250605842374, 1.72391643584779, 0.09083017487072488, 1.3534034377435704, 0.027407711755105972, 0.6463256645178352, 0.04985725333714856, 0.02223301812338533, 0.17820847383142194, 0.1346278555880085, 0.47515664203930846, -0.7798077136439971, 0.0014931873157584183, -0.706341242080366, -0.04378686551150589, -0.011952909932863777, 0.1044681166074564, 0.6698625877053276, 1.1936959366974644, 0.24737041294653575, 1.7505348870749724, -0.16339574093762757, 0.026794955042167196, -0.07102469264150031, -0.12785232971310811, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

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
EXTRA = [0.07812081800851288]
