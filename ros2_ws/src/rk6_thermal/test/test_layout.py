import glob
import math
import os

import pytest

from rk6_thermal import layout as L

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = os.path.join(HERE, 'config', 'sicaklik_kademeleri.yaml')
LAYOUTS = sorted(glob.glob(os.path.join(HERE, 'config', 'yerlesimler', 'yerlesim_*.yaml')))


def test_five_layouts_exist():
    assert len(LAYOUTS) >= 5


@pytest.mark.parametrize('path', LAYOUTS)
def test_layout_meets_pdf_requirements(path):
    lay = L.load(path)
    zones = L.load_zones(LEVELS)
    assert L.check(lay, zones) == []                  # konum gecerli, sinira yakin sicaklik yok
    lv = [L.true_level(o) for o in lay['nesneler']]
    assert lv.count('cok_sicak') >= 2                  # en az 2 fazla sicak (>= 50 C)
    assert lv.count('cok_soguk') >= 2                  # en az 2 fazla soguk (< 0 C)
    assert lv.count('ilik') >= 2                       # en az 2 ilik
    assert {'soguk', 'sicak'} <= set(lv)               # PDF'in uc sinifi da var


def test_layouts_differ():
    pos = [tuple(sorted((o['ad'], o['x'], o['y']) for o in L.load(p)['nesneler'])) for p in LAYOUTS]
    assert len(set(pos)) == len(pos)


def test_randomize_reproducible_and_valid():
    lay = L.load(LAYOUTS[0])
    a, b, c = L.randomize(lay, 7), L.randomize(lay, 7), L.randomize(lay, 8)
    assert a['nesneler'] == b['nesneler'] and a['nesneler'] != c['nesneler']
    L.check(a, L.load_zones(LEVELS))
    assert [o['sicaklik_c'] for o in a['nesneler']] == [o['sicaklik_c'] for o in lay['nesneler']]


def test_world_sdf_kelvin_from_celsius():
    lay = L.load(LAYOUTS[0])
    sdf = L.world_sdf(lay, L.load_zones(LEVELS))
    for o in lay['nesneler']:
        assert f'<model name="{L.model_name(o)}">' in sdf
        assert f'<temperature>{o["sicaklik_c"] + 273.15:.2f}</temperature>' in sdf
    assert '<temperature>293.15</temperature>' in sdf      # ortam 20 C


def test_check_rejects_close_and_unreachable():
    lay = L.normalize({'nesneler': [{'ad': 'a', 'sicaklik_c': 5, 'x': 0.27, 'y': 0.1},
                                    {'ad': 'b', 'sicaklik_c': 5, 'x': 0.28, 'y': 0.12}]})
    with pytest.raises(ValueError):
        L.check(lay)
    far = L.normalize({'nesneler': [{'ad': 'a', 'sicaklik_c': 5, 'x': 0.5, 'y': 0.0}]})
    with pytest.raises(ValueError):
        L.check(far)
    behind = L.normalize({'nesneler': [{'ad': 'a', 'sicaklik_c': 5, 'x': -0.30, 'y': 0.0}]})   # 180 derece
    with pytest.raises(ValueError):
        L.check(behind)


def test_slots_spacing():
    s = L.yuvalar()
    for i, a in enumerate(s):
        for b in s[i + 1:]:
            assert math.hypot(a[0] - b[0], a[1] - b[1]) >= L.MIN_ARALIK_M


def test_empty_target_not_in_world_and_expected_invalid(tmp_path):
    lay = L.load(os.path.join(HERE, 'config', 'yerlesimler', 'gecersiz_testi.yaml'))
    bos = [o for o in lay['nesneler'] if o.get('bos')]
    assert len(bos) == 1 and L.true_level(bos[0]) == 'gecersiz'
    sdf = L.world_sdf(lay)
    assert L.model_name(bos[0]) not in sdf and L.model_name(bos[0]) not in L.bridge_yaml(lay)
    p = tmp_path / 'y.yaml'
    L.dump(lay, str(p))                                # cozulmus dosyada da bos kalir
    again = L.load(str(p))
    assert [o.get('bos', False) for o in again['nesneler']] == [o.get('bos', False) for o in lay['nesneler']]
