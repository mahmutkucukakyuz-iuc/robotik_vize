import math

import pytest

from rk6_mapping.pose_buffer import PoseBuffer, compose, wrap_angle


def test_interpolation_and_wrap():
    b = PoseBuffer()
    b.add(1.0, 0.0, 0.0, math.radians(170))
    b.add(2.0, 1.0, 2.0, math.radians(-170))
    x, y, th = b.interpolate(1.5)
    assert (x, y) == pytest.approx((0.5, 1.0))
    assert abs(wrap_angle(th - math.pi)) < 1e-9       # 170 -> -170 en kisa yaydan 180
    assert b.interpolate(0.5) is None and b.interpolate(2.5) is None
    assert b.interpolate(2.0) == (1.0, 2.0, math.radians(-170))


def test_compose():
    x, y, th = compose((1.0, 2.0, math.pi / 2), (0.1, 0.0, 0.0))
    assert (x, y, th) == pytest.approx((1.0, 2.1, math.pi / 2))


def test_time_reset_clears():
    b = PoseBuffer()
    b.add(5.0, 0, 0, 0)
    b.add(1.0, 1, 1, 0)
    assert b.earliest_time() == 1.0
