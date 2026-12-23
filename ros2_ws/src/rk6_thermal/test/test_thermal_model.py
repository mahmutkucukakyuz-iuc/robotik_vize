import math

import numpy as np
import pytest

from rk6_thermal.ntc import NtcCircuit
from rk6_thermal.thermal_model import (Electrical, FingertipSensor, ThermalParams, box_distance,
                                       equilibrium_c, make_rng)

TH = ThermalParams()
ID = (0.0, 0.0, 0.0, 1.0)


def test_coupling_regions():
    assert TH.coupling(0.0) == pytest.approx(1 / 0.15 - 1 / 4.0)
    assert TH.coupling(0.0015) == TH.coupling(0.0)          # temas esigi dahil
    assert 0 < TH.coupling(0.005) < TH.g_near               # yakin alan, zayif
    assert TH.coupling(0.02) == 0.0 and TH.coupling(0.5) == 0.0   # 20 mm ve otesi: yalniz ortam


def test_box_distance_axis_aligned_and_inside():
    c, s = (0.1, 0.2, 0.015), (0.03, 0.03, 0.03)
    assert box_distance((0.1, 0.2, 0.015), c, ID, s) == 0.0
    assert box_distance((0.1 + 0.015 + 0.0085, 0.2, 0.015), c, ID, s) == pytest.approx(0.0085)
    assert box_distance((0.1, 0.2, 0.015 + 0.015 + 0.01), c, ID, s) == pytest.approx(0.01)


def test_box_distance_rotated():
    yaw = math.radians(45)
    q = (0.0, 0.0, math.sin(yaw / 2), math.cos(yaw / 2))
    # 45 derece donuk kupun kosesi x ekseninde: 0.015 * sqrt(2) uzakta
    corner = 0.015 * math.sqrt(2)
    assert box_distance((corner + 0.002, 0, 0), (0, 0, 0), q, (0.03, 0.03, 0.03)) == pytest.approx(0.002, abs=1e-9)
    assert box_distance((corner - 0.001, 0, 0), (0, 0, 0), q, (0.03, 0.03, 0.03)) == 0.0


def run(sensor, d, t_obj, seconds, dt=0.01):
    for _ in range(int(seconds / dt)):
        sensor.step(dt, 20.0, [(d, t_obj)])
    return sensor.temp_c


def test_far_reads_ambient_only():
    s = FingertipSensor()
    assert run(s, 0.05, 85.0, 10.0) == pytest.approx(20.0)
    assert not s.contact and s.distance == pytest.approx(0.05)


def test_contact_converges_with_bias_toward_ambient():
    s = FingertipSensor()
    t = run(s, 0.0, 85.0, 2.0)
    eq = equilibrium_c(TH, 20.0, 0.0, 85.0)
    assert eq == pytest.approx(20 + 65 * (1 - 0.15 / 4.0))       # ~82.56 C (README)
    assert t == pytest.approx(eq, abs=0.05)
    assert s.contact


def test_contact_time_constant():
    s = FingertipSensor()
    t = run(s, 0.0, 85.0, 0.15)
    eq = equilibrium_c(TH, 20.0, 0.0, 85.0)
    assert (t - 20.0) / (eq - 20.0) == pytest.approx(1 - math.exp(-1), abs=0.02)   # tau 0.15 s


def test_exact_update_independent_of_dt():
    a, b = FingertipSensor(), FingertipSensor()
    assert run(a, 0.0, -18.0, 0.5, dt=0.001) == pytest.approx(run(b, 0.0, -18.0, 0.5, dt=0.05), abs=1e-9)


def test_returns_to_ambient_after_release():
    s = FingertipSensor()
    run(s, 0.0, 85.0, 2.0)
    t = run(s, 0.05, 85.0, 4.0)                       # tau_ambient 4 s
    assert (t - 20.0) / (82.56 - 20.0) == pytest.approx(math.exp(-1), abs=0.02)


def test_adc_matches_ntc_converter_without_error():
    el = Electrical(r0_error=0.0, noise_lsb=0.0)
    c = NtcCircuit()
    for t in (-18.0, 0.0, 25.0, 50.0, 85.0):
        assert el.adc_counts(t) == c.adc_from_temp(t)


def test_adc_noise_is_gaussian_half_lsb():
    el = Electrical(r0_error=0.0, noise_lsb=0.5)
    rng = make_rng(1)
    clean = NtcCircuit().adc_from_temp(25.0, quantize=False)      # nicemlenmemis deger (511.5)
    vals = np.array([el.adc_counts(25.0, rng) for _ in range(4000)])
    assert abs(vals.mean() - clean) < 0.05
    assert 0.3 < vals.std() < 0.8                  # sigma 0.5 LSB + yuvarlama


def test_tolerance_error_shifts_reading():
    c = NtcCircuit()
    hi = Electrical(r0_error=+0.004, noise_lsb=0.0).adc_counts(40.0, None)
    lo = Electrical(r0_error=-0.006, noise_lsb=0.0).adc_counts(40.0, None)
    # +R hatasi -> yuksek ADC -> soguk okuma; -R -> sicak okuma
    assert c.temp_from_adc(hi) <= 40.0 + 0.2 and c.temp_from_adc(lo) >= 40.0 - 0.2
