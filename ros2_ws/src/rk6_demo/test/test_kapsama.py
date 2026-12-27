"""Paneldeki "Haritalanan alan" orani: rapordaki kapsama tanimiyla ayni olmali (ROS gerektirmez)."""
import csv
import os

import numpy as np
import pytest

from rk6_demo.kapsama import Kapsama
from rk6_demo.komutlar import depo_kok
from rk6_mapping import layout as L
from rk6_mapping.map_io import load_map
from rk6_mapping.paths import default_layout


def _harita():
    lay = L.load_layout(default_layout())
    etiket, gorunur = L.ground_truth(lay, 0.05)
    return lay, etiket, gorunur


def test_gorulemeyen_yerler_paydaya_girmez():
    lay, etiket, gorunur = _harita()
    h, w = etiket.shape
    k = Kapsama(default_layout())
    d = np.full((h, w), -1, dtype=np.int8)
    assert k.oran(d.ravel(), w, h, 0.05, lay.harita_origin) == 0.0
    d[etiket == L.GT_FREE] = 0
    d[gorunur] = 100
    # bina disi, duvar ve engel icleri bilinmeyen: yine de %100
    assert (d < 0).mean() > 0.25
    assert k.oran(d.ravel(), w, h, 0.05, lay.harita_origin) == 1.0


@pytest.mark.parametrize('ad', ['soru2_harita', 'soru2_elle_harita'])
def test_rapordaki_kapsama_ile_ayni(ad):
    kok = depo_kok(__file__)
    s = os.path.join(kok or '', 'rapor', 'sonuclar')
    olcut = {'soru2_harita': 'soru2_kesif_metrikler.csv', 'soru2_elle_harita': 'soru2_elle_metrikler.csv'}[ad]
    if not kok or not os.path.exists(os.path.join(s, olcut)):
        pytest.skip('rapor sonucu yok')
    data, meta = load_map(os.path.join(s, ad + '.yaml'))
    with open(os.path.join(s, olcut), encoding='utf-8') as f:
        beklenen = float(next(csv.DictReader(f))['kapsama'])
    h, w = data.shape
    assert Kapsama(default_layout()).oran(data.ravel(), w, h, float(meta['resolution']), meta['_origin'][:2]) == pytest.approx(beklenen, abs=5.1e-5)  # csv 4 hane
