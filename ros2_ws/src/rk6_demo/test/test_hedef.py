"""Haritadan secilen noktaya gitme: gercek plandan uretilen harita ve sanal lazerle kapali cevrim (ROS gerektirmez)."""
import math

import numpy as np
import pytest

from rk6_demo import hedef as H
from rk6_demo import komutlar as K
from rk6_mapping import layout as L
from rk6_mapping.paths import default_layout

ORT = L.load_layout(default_layout())
ETIKET, GORUNUR = L.ground_truth(ORT, 0.05)
VERI = np.full(ETIKET.shape, -1, dtype=np.int8)
VERI[ETIKET == L.GT_FREE] = 12
VERI[GORUNUR] = 97
HARITA = (VERI, 0.05, tuple(ORT.harita_origin))
ACI = np.linspace(-math.pi, math.pi, 180, endpoint=False)


def _tara(poz):
    m = np.asarray(L.raycast(ORT, poz[0], poz[1], ACI + poz[2], 12.0), dtype=float)
    return m, ACI[0], ACI[1] - ACI[0], 0.12


def _sur(hedef, v_max, sure=120.0):
    s, poz, t, en_yakin = H.HedefSurucu(), [1.0, 5.0, 0.0], 0.0, 9.0
    s.ver(t, HARITA, poz, hedef, v_max)
    while s.durum == 'gidiyor' and t < sure:
        tar = _tara(poz)
        en_yakin = min(en_yakin, tar[0].min())
        v, w = s.adim(t, HARITA, poz, tar, 0.0)
        poz[2] += w * 0.1
        poz[0] += v * math.cos(poz[2]) * 0.1
        poz[1] += v * math.sin(poz[2]) * 0.1
        t += 0.1
    return s, poz, en_yakin


@pytest.mark.parametrize('hedef, v', [((3.0, 1.0), 0.3), ((12.0, 7.0), 0.5), ((8.8, 9.3), 0.5)])
def test_odalara_varir_ve_carpmaz(hedef, v):
    s, poz, en_yakin = _sur(hedef, v)
    assert s.durum == 'vardi', s.mesaj
    assert math.hypot(poz[0] - hedef[0], poz[1] - hedef[1]) < 0.2
    assert en_yakin > 0.2          # govde yari kosegeni 0.206 m


def test_ulasilamayan_noktalar():
    s = H.HedefSurucu()
    for nokta, parca in (((12.0, 8.6), 'duvar'), ((-0.8, -0.8), 'henuz'), ((50.0, 5.0), 'disinda')):
        with pytest.raises(H.Ulasilamaz) as e:
            s.ver(0.0, HARITA, (1.0, 5.0, 0.0), nokta)
        if parca != 'duvar':
            assert parca in str(e.value)
        assert s.hedef is None and s.adim(0.0, HARITA, (1.0, 5.0, 0.0), None, 0.0) is None


def test_gorulmemis_alana_gidilmez():
    yari = VERI.copy()
    yari[:, 160:] = -1             # x > 7 m henuz gorulmedi
    with pytest.raises(H.Ulasilamaz, match='henuz haritada yok'):
        H.planla(yari, 0.05, HARITA[2], (1.0, 5.0, 0.0), (12.0, 5.0))


def test_veri_kesilince_ve_engelde_durur():
    s = H.HedefSurucu()
    s.ver(0.0, HARITA, (1.0, 5.0, 0.0), (5.0, 5.0))
    assert s.adim(0.1, HARITA, (1.0, 5.0, 0.0), _tara((1.0, 5.0, 0.0)), 1.5) == (0.0, 0.0)
    assert s.durum == 'birakildi' and 'kesildi' in s.mesaj
    s.ver(0.0, HARITA, (1.0, 5.0, 0.0), (5.0, 5.0))
    engel = (np.full(180, 0.25), ACI[0], ACI[1] - ACI[0], 0.12)
    komutlar = [s.adim(0.1 * i, HARITA, (1.0, 5.0, 0.0), engel, 0.0) for i in range(80)]
    assert s.durum == 'birakildi' and all(k is None or k[0] <= 0.0 for k in komutlar)


def test_istekler():
    assert K.hedef_istegi({'x': 2, 'y': 3.5}) == {'iptal': False, 'x': 2.0, 'y': 3.5, 'v': 0.3}
    assert K.hedef_istegi({'iptal': True}) == {'iptal': True}
    for d in ({'x': 1}, {'x': 'a', 'y': 1}, {'x': 1, 'y': 1, 'v': 0.9}, {'x': float('nan'), 'y': 0}, []):
        with pytest.raises(K.GecersizIstek):
            K.hedef_istegi(d)
    ist = K.soru2_istegi({'mod': 'nokta'})
    assert ist['kayit'] is True and 'kesif:=false' in K.soru2_komutu(ist)
