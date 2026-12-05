import pytest

from rk6_thermal.levels import check_edges, classify, classify_hysteresis

EDGES = [0.0, 15.0, 30.0, 50.0]


@pytest.mark.parametrize('t,level', [(-18, 0), (-0.01, 0), (0.0, 1), (6, 1), (14.99, 1), (15, 2),
                                     (24, 2), (30, 3), (31, 3), (42, 3), (50, 4), (85, 4)])
def test_classify(t, level):
    assert classify(t, EDGES) == level


def test_hysteresis_holds_near_edge():
    assert classify_hysteresis(30.3, EDGES, prev=2, hyst=0.5) == 2
    assert classify_hysteresis(30.6, EDGES, prev=2, hyst=0.5) == 3
    assert classify_hysteresis(29.7, EDGES, prev=3, hyst=0.5) == 3
    assert classify_hysteresis(29.4, EDGES, prev=3, hyst=0.5) == 2
    assert classify_hysteresis(80, EDGES, prev=0, hyst=0.5) == 4


def test_check_edges():
    with pytest.raises(ValueError):
        check_edges([0, 15, 30], 5)
    with pytest.raises(ValueError):
        check_edges([0, 30, 15, 50], 5)
