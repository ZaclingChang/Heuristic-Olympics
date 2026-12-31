"""Parallel carving with a preview of the upcoming gate sequence."""
import math

import numpy as np
from olympics.sdk.policy_api import AthletePolicy


class SubmittedPolicy(AthletePolicy):
    name = "Slalom"

    def reset(self, meta):
        self.params = [0.0, -0.03, 0, 0.03, 0.26, 0.012, 0.1, 0.46]
        self.low = meta["action_low"]
        self.high = meta["action_high"]
        self.edge = 0.
        self.lateral_speed = 0.

    def act(self, obs):
        s, y, _ = obs["slope_pos"]
        u, v, _ = obs["slope_vel"]
        u0, damp, lean_k, offset, limit, lead2, angle, final = self.params
        fade=min(1., max(0.,(s-17.)/5.))
        # Preview the 8 m alternating gates. Allow extra lead at high speed
        # and for the shorter spacing between gates four and five.
        k = math.pi / 8
        a = .56
        lead = .19 + .02 * max(0., u - 6.7)
        lead += lead2*fade
        d = s + lead * u
        d += .55 * min(1., max(0., (s - 32.) / 4.))
        target = -math.cos(k * d) * a
        tangent = math.sin(k * d) * a * k
        curvature = -target * k * k
        if d < 4:
            target = a * k * d * d / 8
            tangent = a * k * d / 4
            curvature = a * k / 4
        else:
            target += a * k * 2 * max(0., (8 - d) / 4) ** 2
        if d >= 40:
            target = a
            tangent = curvature = 0.

        # The final gate is followed by a wide straight. Aim farther into
        # that gate instead of setting up for an immediate reversal.
        if s > 32.:
            target += final * min(1., (s - 32.) / 3.)
        target -= offset*max(0.,1.-abs(s-27.)/5.)
        self.lateral_speed += .85 * (v - self.lateral_speed)
        heading = self.lateral_speed / max(u, 1.8)
        error = target - y - lead * self.lateral_speed
        command = 2.75 * curvature + .54 * error + 1.3 * (tangent - heading)
        cap=.261+fade*(limit-.261)
        self.edge += .375 * (min(cap, max(-cap, command)) - self.edge)
        # Balance the lateral force by leaning into the turn. Limit the
        # lean near the start, where the skis generate little side force.
        lean = .9 * min(1., .5 + u * .14)
        q = np.zeros(43)
        q[[15, 29]] = .2
        q[[16, 30]] = .2, -.2
        q[[18, 32]] = 1.28
        q[[23, 37]] = 1.047, -1.047
        q[[5, 11]] = -self.edge
        # Roll toward the centreline instead of piling into a turn with one ski unloaded.
        w,x,b,c=obs["root_quat"]
        omega=obs["root_angvel"][0]
        roll=2*(w*x+c*b)
        q[[1, 7]] = -self.edge * (lean+fade*lean_k) + fade*(damp*omega+u0*roll)
        q[[5, 11]] += angle*fade*roll
        return np.clip(q, self.low, self.high)
