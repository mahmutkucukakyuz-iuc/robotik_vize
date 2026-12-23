"""Zaman damgali 2B poz tamponu ve interpolasyon (ROS gerektirmez).

Haritalama, her taramayi tam o taramanin zaman damgasindaki robot pozuyla isler. Odometri
(gercek poz, 50 Hz) iki ornegi arasinda dogrusal (aci icin en kisa yay) interpolasyon yapilir;
boylece robot donerken tarama bir onceki/sonraki pozla islenip duvarlar "bulasmaz".
"""
from bisect import bisect_left
from collections import deque
import math


def wrap_angle(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def yaw_from_quat(qx, qy, qz, qw):
    return math.atan2(2.0 * (qw * qz + qx * qy), 1.0 - 2.0 * (qy * qy + qz * qz))


def compose(pose, offset):
    """pose (x, y, yaw) ∘ offset (x, y, yaw): govdeye gore sabit sensor ofsetini dunyaya tasir."""
    x, y, th = pose
    ox, oy, oth = offset
    c, s = math.cos(th), math.sin(th)
    return (x + c * ox - s * oy, y + s * ox + c * oy, wrap_angle(th + oth))


class PoseBuffer:
    def __init__(self, max_age=10.0):
        self.max_age = float(max_age)
        self.t = deque()
        self.p = deque()

    def add(self, t, x, y, yaw):
        if self.t and t <= self.t[-1]:
            if t == self.t[-1]:
                return
            # zaman geri gitti (simulasyon sifirlandi / bag basa sardi): tamponu bosalt
            self.t.clear()
            self.p.clear()
        self.t.append(t)
        self.p.append((x, y, yaw))
        while self.t and self.t[-1] - self.t[0] > self.max_age:
            self.t.popleft()
            self.p.popleft()

    def latest_time(self):
        return self.t[-1] if self.t else None

    def earliest_time(self):
        return self.t[0] if self.t else None

    def interpolate(self, t, tol=1e-6):
        """t anindaki poz; tampon t'yi kapsamiyorsa None."""
        if not self.t or t < self.t[0] - tol or t > self.t[-1] + tol:
            return None
        ts = self.t
        i = bisect_left(ts, t)
        if i < len(ts) and abs(ts[i] - t) <= tol:
            return self.p[i]
        if i == 0:
            return self.p[0]
        if i >= len(ts):
            return self.p[-1]
        t0, t1 = ts[i - 1], ts[i]
        a = (t - t0) / (t1 - t0)
        x0, y0, th0 = self.p[i - 1]
        x1, y1, th1 = self.p[i]
        return (x0 + a * (x1 - x0), y0 + a * (y1 - y0), wrap_angle(th0 + a * wrap_angle(th1 - th0)))
