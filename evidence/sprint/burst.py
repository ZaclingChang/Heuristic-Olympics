import numpy as np, math
from olympics.sdk import AthletePolicy
P = [8.0, 0.09920474304278945, 0.5562090404022892, 0.7599145111499943, 0.3955428868897041, 0.25570823499376, -0.12570887102753728, 0.04887377391127531, -0.027639146309862528, -0.015226615502059884, 0.008002651676301056, 0.27117289552528906, 1.724423253182526, 0.09179387249018099, 1.3688065283013275, 0.025002604708348652, 0.6638859827324209, 0.04707121526541738, 0.005138149872504, 0.20283000870155404, 0.08485317519969879, 0.5027651541130169, -0.7090845847498699, 0.0016230654040763205, -0.5132359016322485, -0.038979549883605344, -0.014257772455739037, 0.09754089245896981, 0.5970768160245563, 1.1811305381249118, 0.21010884616087652, 1.9223679697882254, -0.1569650685551225, 0.019249241658562365, -0.06831539187664491, -0.15175083215183013, -0.010306982425258166, -0.003052332631212952, -0.037220876933949855, 0.036844764934698196, 0.0012310699898941003, -0.0007608253350564747]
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
