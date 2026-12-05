import pytest

from rk6_thermal.ntc import NtcCircuit

C = NtcCircuit()


def test_25c_is_half_scale():
    assert C.r_ntc(25.0) == pytest.approx(10000.0)
    assert C.adc_from_temp(25.0) in (511, 512)


@pytest.mark.parametrize('t', [-18.0, 0.0, 6.0, 15.0, 24.0, 30.0, 31.0, 42.0, 50.0, 85.0])
def test_roundtrip_within_one_step(t):
    back = C.temp_from_adc(C.adc_from_temp(t))
    assert abs(back - t) <= C.step_c(t) / 2 + 1e-9


def test_resolution_reasonable():
    assert C.step_c(25.0) < 0.15
    assert C.step_c(85.0) < 0.5
    assert C.step_c(-18.0) < 0.3


def test_hot_means_low_adc():
    assert C.adc_from_temp(85.0) < C.adc_from_temp(25.0) < C.adc_from_temp(-18.0)


def test_open_or_short_is_invalid():
    assert C.temp_from_adc(0) is None
    assert C.temp_from_adc(C.adc_max) is None


def test_3v3_board_also_works():
    c = NtcCircuit(supply_v=3.3, adc_vref=3.3, adc_bits=12)
    assert abs(c.temp_from_adc(c.adc_from_temp(31.0)) - 31.0) < 0.05
