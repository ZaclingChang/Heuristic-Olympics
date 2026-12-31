"""Ballistic single front flip with a feedback-controlled release."""
import math

import numpy as np
from olympics.sdk.policy_api import AthletePolicy


class SubmittedPolicy(AthletePolicy):
    name = "Front tuck"

    def reset(self, meta):
        self.low = meta["action_low"]
        self.high = meta["action_high"]
        self.launch = self.release = self.landing = None
        self.angle = 0.
        self.history = []
        self.report = {}

    def act(self, obs):
        t = obs["time"][0]
        x, _, z = obs["root_pos"]
        w, i, j, k = obs["root_quat"]
        pitch = math.atan2(2 * (w * j - i * k), 1 - 2 * (j * j + i * i))
        self.angle += (pitch - self.angle + math.pi) % (2 * math.pi) - math.pi
        ramp = min(1., t / .5)
        hip, knee, ankle, waist = -.8, 1.2, -0.52384, .25
        shoulder = .2
        if -13 < x < -2.3:
            # Counter the forward rotation induced by the curved approach.
            drift = pitch + obs["surface_slope"][0] - 0.16199
            ankle += min(.17, 0.99332 * max(0., drift))

        if x >= -0.82597 and self.launch is None:
            self.launch = t
        if self.launch is not None:
            dt = t - self.launch
            hip, knee, ankle, waist = -.45, .05, -0.37711, .05
            shoulder = .45
            if dt >= .18:
                hip, knee, ankle, waist = -2.05, 2.4, -.4, .4
                shoulder = -.5
            if self.release is None and dt > .44 and obs["airborne"][0]:
                # Approximate the center of mass in the compact pose, then
                # intersect its parabola with the inclined landing plane.
                m = .48773259
                c, s = math.cos(pitch), math.sin(pitch)
                alt = (z + m * x - 7.5 - m * 2.5 + .125 * (m * c - s)
                       - .01 * (m * s + c))
                self.history.append((t, alt, self.angle))
                t0, h0, p0 = self.history[max(0, len(self.history) - 9)]
                span = t - t0
                if span > .1:
                    speed = (alt - h0) / span - 4.905 * span
                    omega = (self.angle - p0) / span
                    rem = (speed + math.sqrt(max(0., speed**2 + 19.62 * (alt - .77)))) / 9.81
                    # Angular speed drops after the legs open.
                    predicted = self.angle + omega * (0.32143 * rem + .03)
                    if predicted >= 6.57571 or rem < .15:
                        self.release = t
                        self.report["open"] = [t, self.angle, alt, speed, omega, rem, predicted]
            if obs["landed"][0] and self.landing is None:
                self.landing = t
                self.report["impact"] = [t, self.angle, obs["root_angvel"][1], obs["joint_pos"][0], obs["joint_pos"][3], obs["joint_pos"][4]]
            if self.release is not None or self.landing is not None:
                hip, knee, ankle, waist = -.8, 1.2, -.55, .1
                shoulder = .2
                if self.landing is not None:
                    error = max(-.6, min(.6, pitch - .454))
                    waist -= 0.76037 * error
                    hip -= 0.04052 * error

        q = np.zeros(43)
        q[[15, 29]] = shoulder
        q[[16, 30]] = .2, -.2
        q[[18, 32]] = 1.3 if shoulder == -.5 else 1.28
        q[[23, 37]] = 1.047, -1.047
        q[[0, 6]] = ramp * hip
        q[[3, 9]] = ramp * knee
        q[[4, 10]] = ramp * ankle
        q[14] = ramp * waist
        return np.clip(q, self.low, self.high)
