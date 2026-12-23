"""thermal_monitor'un yayinladigi Temperature.variance: gurultu modelinden (ADC adimi x sigma)."""
import math

import numpy as np

from rk6_thermal.ntc import NtcCircuit
from rk6_thermal.thermal_model import Electrical


def test_reading_std_matches_simulated_noise():
    c = NtcCircuit()
    for temp in (-15.0, 20.0, 50.0, 85.0):
        el = Electrical(noise_lsb=0.5)
        rng = np.random.default_rng(0)
        vals = [c.temp_from_adc(int(el.adc_counts(temp, rng))) for _ in range(4000)]
        sd = c.reading_std_c(temp, 0.5)
        assert abs(np.std(vals) - sd) / sd < 0.15, (temp, np.std(vals), sd)


def test_two_finger_std_at_85c_near_measured():
    # olculen karar penceresi std (iki parmak ortalamasi) 85-95 C'de ~0.146 C idi
    c = NtcCircuit()
    sd2 = math.sqrt(2 * c.reading_std_c(85.0, 0.5) ** 2) / 2
    assert 0.10 < sd2 < 0.18
