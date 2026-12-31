"""Ski jump with pitch regulation by angle of attack."""
import math

import numpy as np
from olympics.sdk.policy_api import AthletePolicy


class SubmittedPolicy(AthletePolicy):
    name = "Glide"

    def reset(self, meta):
        self.low = meta["action_low"]
        self.high = meta["action_high"]
        self.push = self.touch = self.ground = None
        self.trim = 0.

    def act(self, obs):
        t = obs["time"][0]
        x = obs["root_pos"][0]
        u, _, w = obs["root_linvel"]
        phase = obs["phase"][0]
        h = obs["height_above_slope"][0]
        qw, qx, qy, qz = obs["root_quat"]
        pitch = math.atan2(2 * (qw * qy - qx * qz), 1 - 2 * (qy * qy + qx * qx))
        ramp = min(1., t / .72328)
        knee, hip, ankle, waist = 1.52865, -1.44531, -.63745, .28
        if -5.12136 < x < -3.46418:
            ankle += 0.00096
        spread = 0.
        if x >= -.96148 and self.push is None:
            self.push = t
        if self.push is not None:
            elapsed = t - self.push
            hip, knee, ankle, waist = -.62158, .12108, -.20478, .25726
            if elapsed >= .18:
                # The pitch target rises smoothly as the flight path steepens.
                tau = max(0., elapsed - .35)
                target = 1.17842 - max(0., .88 - tau)**2 * .32
                self.trim += .16 * ((pitch - target) - self.trim)
                correction = max(-.22, min(.22, self.trim)) * min(1., tau * 3)
                hip = -.87304 + .4 * correction
                knee = .22629
                incidence = .5322 - 1.36991 * correction
                ankle = math.atan2(-w, u) - incidence - pitch - hip - knee
                spread = .27193
                waist = .41339
            # h is vertical distance to the snow, with derivative w + u tan(28°).
            if phase == 2 or (x > 1. and w + .532 * u < 0 and h < 1.65):
                self.touch = t
            if self.touch is not None:
                if phase == 2 and self.ground is None:
                    self.ground = t
                # Align the skis and let the knees absorb the impact.
                knee = .95
                hip = obs["slope_angle_rad"][0] - pitch - .5 * knee - .06
                ankle = .06 - .5 * knee + .015
                waist = .45 - pitch
                if self.ground is not None:
                    f = min(1., (t - self.ground) / .15)
                    hip += f * (-.75 - hip)
                    knee += f * (1. - knee)
                    ankle += f * (-.5 - ankle)
                    waist += f * (.05 - waist)
                spread = 0.

        q = np.zeros(43)
        q[[15, 29]] = .2
        q[[16, 30]] = .2, -.2
        q[[18, 32]] = 1.28
        q[[23, 37]] = 1.047, -1.047
        q[[0, 6]] = ramp * hip
        q[[3, 9]] = ramp * knee
        q[[4, 10]] = ramp * ankle
        q[[2, 8]] = spread, -spread
        q[14] = ramp * waist
        return np.clip(q, self.low, self.high)
