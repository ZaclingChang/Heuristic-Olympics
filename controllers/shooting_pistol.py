"""Five-shot ballistic servo with independent ankle damping."""
import numpy as np
from olympics.sdk.policy_api import AthletePolicy


STAND = np.zeros(44)
STAND[[15, 16, 18, 23, 29, 30, 32, 37]] = [.2, .2, 1.28, 1.04, .2, -.2, 1.28, -1.04]


class SubmittedPolicy(AthletePolicy):
    name = 'Sightline'
    params = [.033, 0, -.075, -.01, .95, .45, .55, .05, .0015]

    def reset(self, meta):
        self.low, self.high = meta['action_low'], meta['action_high']
        self.corr = np.zeros(2)
        self.prev = None

    def act(self, obs):
        ankle, hip, pitch, roll, rise, ki, kp, damp, radius = self.params
        t = obs['time'][0]
        a = STAND.copy()
        u = min(t / rise, 1.)
        u *= u * (3. - 2. * u)
        a[[4, 10]] = ankle * u + damp * obs['root_linvel'][0]
        a[[0, 6]] = hip * u
        a[29] += u * (-1.48 + pitch)
        a[30] += u * (roll + .2)

        # Include the translating pistol and solve the time to the target plane.
        v = 160 * obs['muzzle_dir'] + obs['pistol_linvel']
        dx = obs['target_center'] - obs['muzzle_pos']
        tf = dx[0] / max(v[0], 1.)
        self.err = v[1:] * tf - dx[1:]
        self.err[1] -= 4.905 * tf * tf

        # Resolve displacement along the rolled pistol axes before the PI update.
        w, x, y, z = obs['pistol_quat']
        c, s = 1 - 2 * (x*x + z*z), 2 * (w*x + y*z)
        ey, ez = self.err
        err = np.array([c*ey + s*ez, -s*ey + c*ez])
        cooldown = obs['cooldown_remaining'][0]
        if t >= rise and cooldown <= .28:
            self.corr -= ki * np.clip(err, -1., 1.) / 9.5
            if self.prev is not None:
                self.corr -= kp * (err - self.prev) / 9.5
            self.prev = err
        else:
            # Keep the immediate recoil transient out of the integrator.
            self.prev = None
        a[35], a[34] = self.corr[0], -self.corr[1]
        deadline = 6.9 + .70 * obs['shots_fired'][0]
        a[-1] = float(t > rise and cooldown <= 0 and
                      (np.linalg.norm(self.err) < radius or t > deadline))
        return np.clip(a, self.low, self.high)
