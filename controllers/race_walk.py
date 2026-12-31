import numpy as np, math
from olympics.sdk import AthletePolicy
P = [8.0, 0.052138116315237085, 0.19215983091003264, 0.37943901330842195, 0.25961949463831524, 0.4885700585870675, -0.09657776210153035, 0.09433701296250316, 0.050165706949900815, -0.16074600463875227, 0.015400557277743379, 0.8309175532222369, 1.2114620369894786, 0.05042589937328611, 1.2627467834587076, 0.033883412993328865, 0.6635375059726358, 0.062347983083311506, -0.07595639114189713, 0.16682320237694664, 0.12952386379287778, 0.6018667178882675, -0.34699432735070457, -0.005359521754441243, -0.5739267673990921, -0.03799506387123508, 0.03650810687908421, 0.17973185513060497, 0.9394382665470999, 0.9387338473227989, 0.4604772087688365, 1.2926960039025512, -0.14448759279811074, 0.0051583969635802755, -0.17424235642842067, -0.2018202943750216, -0.02142645359600525, 0.004560851735525929, -0.18185925288692728, 0.030451840229480786, -0.010443057973334554, -0.05154902227639669, 0.35415856488476993, 0.0266971044966287, -0.010967538346854835]

class SubmittedPolicy(AthletePolicy):
    """Alternating leg oscillator with stance, foot placement and speed feedback."""
    name = 'Continuous support'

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
        N, A, phase, L, bend, coupling, lag, bias, lean, ank, arm, armph, kp, kd, kr, dr, ky, dy, gv, gy, cy, ramp, ankp, ankd, ankr, ard, hr, ankb, fp, fr, turn, vgoal, vfb, vA, va, vc, ys, yc, aa, ab, hs, hc, width, forward, down = P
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
                lift = max(0, (math.sin(q + lag) - width) / (1 - width))
                knee = b * (bend + L * lift - down * max(0, -sw))
                # Phase weight shifts control between support and swing.
                stance = 0.5 - 0.5 * sw
                hip = -knee * coupling + A * u * math.cos(q) + (bias + vfb * err) * u + vA * err * u * math.cos(q)
                roll = -sign * hr * b
                # Support corrects attitude. Swing corrects placement and lane error.
                hp = hip - forward * u * lift + u * (hs * math.sin(q * 2) + hc * math.cos(q * 2)) + (kp * p + kd * wy) * stance + (gv * (1.1 * u - vx) - fp * p) * (1 - stance)
                rr = roll + (kr * r + dr * wx) * stance + (gy * vy + cy * Y + vc * h - fr * r) * (1 - stance)
                a[6 * i:6 * i + 6] = [hp, rr, (ky * stance - turn * (1 - stance)) * h + dy * wz + u * (ys * sw + yc * math.cos(q)), knee, -hip - knee + (ank + va * err) * u + ankb * (vx - 0.7 * u) + ankp * p + ankd * wy + u * (aa * sw + ab * math.cos(q)), -roll + ankr * r + ard * wx]
                a[15 + i * 14] = 0.2 - arm * u * math.cos(q + armph)
        return np.clip(a, self.lo, self.hi)
