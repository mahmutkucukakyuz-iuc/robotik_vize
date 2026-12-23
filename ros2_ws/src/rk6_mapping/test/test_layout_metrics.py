"""Yerlesim -> gercek izgara, SDF uretimi ve metrik testleri."""
import os

import numpy as np
import pytest

from rk6_mapping import layout as L
from rk6_mapping.metrics import compare

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORTAM = os.path.join(PKG, 'config', 'ortam.yaml')


def _toy(tmp_path):
    p = tmp_path / 'o.yaml'
    p.write_text("""
dunya_adi: t
duvar_kalinligi: 0.2
duvar_yuksekligi: 1.0
duvarlar:
  - [0, 0, 2, 0]
  - [0, 2, 2, 2]
  - [0, 0, 0, 2]
  - [2, 0, 2, 2]
kutular: []
silindirler:
  - [1.5, 1.5, 0.15, 1.0]
robot_baslangic: [0.5, 0.5, 0]
harita: {origin: [-0.5, -0.5], genislik: 3.0, yukseklik: 3.0}
""")
    return L.load_layout(str(p))


def test_ground_truth_toy(tmp_path):
    lay = _toy(tmp_path)
    lab, vis = L.ground_truth(lay, 0.1)
    assert lab.shape == (30, 30)
    # duvar x in [-0.1, 0.1] -> sutun 4, 5 dolu; ic bos; dis degerlendirme disi
    assert lab[10, 4] == L.GT_OCC and lab[10, 5] == L.GT_OCC and lab[10, 6] == L.GT_FREE
    assert lab[10, 3] == L.GT_OUTSIDE
    assert vis[10, 5] and not vis[10, 4]
    # silindir merkez hucresi dolu, gorulemez; kenari gorulebilir
    assert lab[20, 20] == L.GT_OCC and not vis[20, 20]
    assert lab[20, 18] == L.GT_OCC and vis[20, 18]


def test_world_sdf_in_sync_with_layout():
    lay = L.load_layout(ORTAM)
    with open(os.path.join(PKG, 'worlds', 'rk6_harita_dunyasi.sdf'), encoding='utf-8') as f:
        assert f.read() == L.generate_sdf(lay), 'ortam.yaml degisti: ros2 run rk6_mapping dunya_uret'


@pytest.mark.parametrize('res', [0.05, 0.1, 0.2])
def test_real_layout_faces_not_on_cell_boundary(res):
    lay = L.load_layout(ORTAM)
    assert L.faces_on_cell_boundary(lay, res) == []
    lab, vis = L.ground_truth(lay, res)
    assert (lab == L.GT_FREE).sum() > 0 and vis.sum() > 0
    # bina disi ile ic birbirine karismamali (kapali bina)
    assert lab[0, 0] == L.GT_OUTSIDE


def test_metrics_perfect_and_errors(tmp_path):
    lay = _toy(tmp_path)
    lab, vis = L.ground_truth(lay, 0.1)
    m = np.full(lab.shape, -1, dtype=np.int8)
    m[lab == L.GT_FREE] = 0
    m[vis] = 100
    r = compare(m, lab, vis, 0.1)
    assert r['dogruluk'] == 1.0 and r['dolu_precision'] == 1.0 and r['dolu_recall'] == 1.0
    assert r['bos_iou'] == 1.0 and r['kapsama'] == 1.0
    m2 = m.copy()
    free_idx = np.argwhere(lab == L.GT_FREE)[:10]
    m2[tuple(free_idx.T)] = 100                     # 10 yanlis dolu
    r2 = compare(m2, lab, vis, 0.1)
    assert r2['yanlis_dolu_hucre'] == 10
    assert r2['dolu_precision'] == pytest.approx(vis.sum() / (vis.sum() + 10))
    m3 = np.full(lab.shape, -1, dtype=np.int8)
    assert np.isnan(compare(m3, lab, vis, 0.1)['dogruluk'])
    assert compare(m3, lab, vis, 0.1)['kapsama'] == 0.0


def test_accuracy_counts_outside_known_as_error(tmp_path):
    lay = _toy(tmp_path)
    lab, vis = L.ground_truth(lay, 0.1)
    m = np.full(lab.shape, -1, dtype=np.int8)
    m[lab == L.GT_FREE] = 0
    m[vis] = 100
    n_known = int((m >= 0).sum())
    m[lab == L.GT_OUTSIDE] = -1
    out_idx = np.argwhere(lab == L.GT_OUTSIDE)[:7]
    m[tuple(out_idx.T)] = 0                         # bina disina tasan 7 bos hucre
    r = compare(m, lab, vis, 0.1)
    assert r['dis_bolgede_bilinen'] == 7
    assert r['dogruluk'] == pytest.approx(n_known / (n_known + 7))
    assert r['dengeli_dogruluk'] == 1.0             # bina ici siniflama kusursuz


def test_occupancy_fraction(tmp_path):
    lay = _toy(tmp_path)
    fr = L.occupancy_fraction(lay, 0.1)
    lab, _ = L.ground_truth(lay, 0.1)
    assert fr[10, 4] == 1.0 and fr[10, 5] == 1.0 and fr[10, 6] == 0.0
    assert fr[20, 20] == 1.0                        # silindir merkezi
    assert ((fr > 0) == (lab == L.GT_OCC)).mean() > 0.99
    real = L.load_layout(ORTAM)
    fr5 = L.occupancy_fraction(real, 0.05)
    # y = 4 koridor duvarinin ust yuzu (y = 4.075) [4.05, 4.10] hucresini tam ortadan boler
    assert fr5[101, 120] == pytest.approx(0.5)
    lab5, vis5 = L.ground_truth(real, 0.05)
    r = compare(np.where(vis5, 100, -1).astype(np.int8), lab5, vis5, 0.05, fr5)
    assert r['dolu_recall_yari'] == 1.0
    assert r['gorunur_yari'] + r['gorunur_yari_alti'] + r['gorunur_yari_ustu'] == int(vis5.sum())
