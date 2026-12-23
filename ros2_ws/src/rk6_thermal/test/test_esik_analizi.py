"""Uctan uca cevrimdisi benzetim (isil model + ADC gurultusu + NTC + karar filtresi): esik yakinindaki
nesneler dogru siniflanir. Denetimde Gazebo'da 0/6 yanlis cikan sicakliklar dahil."""
import numpy as np
import pytest

from rk6_thermal.esik_analizi import dokunus
from rk6_thermal.levels import classify

EDGES = [0.0, 15.0, 30.0, 50.0]
DENETIM = [-1.0, -0.5, 14.5, 30.5, 51.0, 51.5]
ESIK_YAKINI = [-0.5, 0.5, 14.5, 15.5, 29.5, 30.5, 49.5, 50.5]


@pytest.mark.parametrize('temp', sorted(set(DENETIM + ESIK_YAKINI)))
def test_near_edge_classified_correctly(temp):
    for seed in range(3):
        lv, est, sure = dokunus(temp, np.random.default_rng(seed), yontem='yeni')
        assert lv == classify(temp, EDGES), (temp, seed, est)
        assert abs(est - temp) < 0.15
        assert sure < 8.0


@pytest.mark.parametrize('temp', [30.5, 51.5, -0.5])
def test_old_method_was_wrong_here(temp):
    """Duzeltmeden onceki yontem bu sicakliklarda hep yanlis karar veriyordu (denetim bulgusu)."""
    lv, _, _ = dokunus(temp, np.random.default_rng(0), yontem='eski')
    assert lv != classify(temp, EDGES)


@pytest.mark.parametrize('temp', [-18.0, 8.0, 26.0, 40.0, 85.0])
def test_far_from_edge_fast_and_correct(temp):
    lv, est, sure = dokunus(temp, np.random.default_rng(1), yontem='yeni')
    assert lv == classify(temp, EDGES) and sure < 2.0      # uzatma yok
