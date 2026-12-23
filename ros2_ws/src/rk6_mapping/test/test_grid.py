"""Bresenham ve log-odds guncelleme testleri (ROS gerektirmez)."""
import math
import random

import numpy as np
import pytest

from rk6_mapping.grid import LogOddsGrid, bresenham, bresenham_batch


def test_bresenham_simple():
    assert bresenham(0, 0, 3, 0) == [(0, 0), (1, 0), (2, 0), (3, 0)]
    assert bresenham(0, 0, 0, -2) == [(0, 0), (0, -1), (0, -2)]
    assert bresenham(0, 0, 3, 3) == [(0, 0), (1, 1), (2, 2), (3, 3)]
    assert bresenham(2, 2, 2, 2) == [(2, 2)]


def test_bresenham_properties():
    rnd = random.Random(1)
    for _ in range(500):
        x0, y0, x1, y1 = (rnd.randint(-40, 40) for _ in range(4))
        c = bresenham(x0, y0, x1, y1)
        assert c[0] == (x0, y0) and c[-1] == (x1, y1)
        assert len(c) == max(abs(x1 - x0), abs(y1 - y0)) + 1
        for (a, b), (p, q) in zip(c, c[1:]):          # 8-komsu adimlar
            assert max(abs(a - p), abs(b - q)) == 1


def test_batch_equals_scalar():
    rnd = random.Random(7)
    x0, y0 = 5, -3
    ends = [(rnd.randint(-60, 60), rnd.randint(-60, 60)) for _ in range(300)] + [(x0, y0)]
    xs, ys, ray, last = bresenham_batch(x0, y0, [e[0] for e in ends], [e[1] for e in ends])
    for i, (ex, ey) in enumerate(ends):
        m = ray == i
        got = list(zip(xs[m].tolist(), ys[m].tolist()))
        assert got == bresenham(x0, y0, ex, ey)
        assert last[m].sum() == 1 and last[m][-1]


def _grid(**kw):
    p = dict(width_m=4.0, height_m=2.0, resolution=0.1, origin_x=0.0, origin_y=0.0,
             l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5)
    p.update(kw)
    return LogOddsGrid(**p)


def test_single_hit_free_and_occupied():
    g = _grid()
    # lazer (0.55, 1.05), tek isin +x yonunde 2.0 m'de engel
    g.integrate_scan((0.55, 1.05, 0.0), [2.0], 0.0, 0.0, 0.1, 10.0)
    occ = g.to_occupancy()
    row = 10
    assert occ[row, 25] == round(100 / (1 + math.exp(-0.85)))   # uc hucre dolu: 70
    assert all(occ[row, c] == round(100 / (1 + math.exp(0.4))) for c in range(5, 25))  # bos: 40
    assert occ[row, 26] == -1 and occ[row + 1, 10] == -1          # gozlenmeyen: bilinmeyen
    assert g.observed.sum() == 21


def test_max_range_ray_has_no_endpoint():
    g = _grid()
    g.integrate_scan((0.55, 1.05, 0.0), [float('inf')], 0.0, 0.0, 0.1, 10.0, max_range=1.0)
    occ = g.to_occupancy()
    assert (occ[10, 5:16] == 40).all()       # 1.0 m boyunca bos, uc hucre dahil bos
    assert (occ >= 50).sum() == 0            # hicbir hucre dolu degil
    g2 = _grid()
    g2.integrate_scan((0.55, 1.05, 0.0), [3.0], 0.0, 0.0, 0.1, 10.0, max_range=1.0)  # max_range otesi
    assert (g2.to_occupancy() >= 50).sum() == 0
    g3 = _grid()
    g3.integrate_scan((0.55, 1.05, 0.0), [float('nan'), 0.05, -float('inf')], 0.0, 0.1, 0.1, 10.0)
    assert g3.observed.sum() == 0            # gecersiz isinlar atlanir


def test_clamp_and_repeated_updates():
    g = _grid()
    for _ in range(50):
        g.integrate_scan((0.55, 1.05, 0.0), [2.0], 0.0, 0.0, 0.1, 10.0)
    assert g.L[10, 25] == pytest.approx(3.5)
    assert g.L[10, 10] == pytest.approx(-2.0)
    # clamp sayesinde engel kalkinca birkac taramada bos olur
    for _ in range(14):
        g.integrate_scan((0.55, 1.05, 0.0), [float('inf')], 0.0, 0.0, 0.1, 10.0, max_range=3.0)
    assert g.to_occupancy()[10, 25] <= 25


def test_hit_cell_not_cleared_in_same_scan():
    g = _grid()
    # iki isin: biri (2.0, 0) noktasinda vurur, digeri ayni hucreden sıyirarak gecer
    a = math.atan2(0.0, 2.0)
    g.integrate_scan((0.55, 1.05, 0.0), [2.0, 2.6], a, 0.0001, 0.1, 10.0)
    assert g.L[10, 25] == pytest.approx(0.85)


def test_bad_params():
    with pytest.raises(ValueError):
        _grid(l_free=0.4)


def _wall_scan(n=720, wall_y=-1.0):
    """Sensor (0,0); y = wall_y'de sonsuz duvar. Donus: (ranges, angle_min, inc, acilar)."""
    inc = 2 * math.pi / n
    a = -math.pi + inc * np.arange(n)
    with np.errstate(divide='ignore'):
        r = np.where(np.sin(a) < -1e-9, wall_y / np.sin(a), np.inf)
    return r, -math.pi, inc, a


def test_grazing_filter_removes_grazing_keeps_normal():
    from rk6_mapping.grid import grazing_filter
    r, a0, inc, a = _wall_scan()
    f = grazing_filter(r, a0, inc, 10.0)
    # duvarla aci = |sin(a)|: 10 dereceden dik olanlar kalir, siyirma acililar atilir
    inc_deg = np.degrees(np.arcsin(np.abs(np.sin(a))))
    fin = np.isfinite(r)
    assert np.isfinite(f[fin & (inc_deg > 11)]).all()
    assert np.isnan(f[fin & (inc_deg < 9)]).all()
    assert np.isinf(f[~fin]).all()                       # sonsuzlar oldugu gibi
    assert np.array_equal(grazing_filter(r, a0, inc, 0.0), r, equal_nan=True)


def test_grazing_filter_removes_mixed_pixel_keeps_edges():
    from rk6_mapping.grid import grazing_filter
    n = 360
    inc = 2 * math.pi / n
    r = np.full(n, 2.0)                  # sensor merkezli daire (dik gelis)
    r[100:120] = 5.0                     # arkada uzak yuzey (kenarlar gercek)
    r[200] = 3.5                         # karisik piksel: iki komsudan da kopuk
    f = grazing_filter(r, -math.pi, inc, 10.0)
    assert np.isnan(f[200])
    assert np.isfinite(f[[99, 100, 119, 120, 150, 10]]).all()


def test_mask_beams():
    from rk6_mapping.grid import mask_beams
    n = 1440
    inc = 2 * math.pi / n
    r = np.ones(n)
    f = mask_beams(r, -math.pi, inc, [-135.0, -45.0, 45.0, 135.0])
    assert np.isnan(f).sum() == 4
    assert all(np.isnan(f[i]) for i in (180, 540, 900, 1260))
    assert np.array_equal(mask_beams(r, -math.pi, inc, []), r)


def test_read_params_overrides():
    # bag_mapper -> mapper_node rclpy ister; ROS ortami yuklu degilse bu test atlanir
    pytest.importorskip('rclpy')
    from rk6_mapping.bag_mapper import read_params
    p = read_params(None, ['resolution=0.1', 'beam_step=4', 'ignore_beam_angles=[]'])
    assert p['resolution'] == 0.1 and p['beam_step'] == 4 and p['ignore_beam_angles'] == []
    q = read_params(None, [])
    assert q['ignore_beam_angles'] == [-135.0, -45.0, 45.0, 135.0]
