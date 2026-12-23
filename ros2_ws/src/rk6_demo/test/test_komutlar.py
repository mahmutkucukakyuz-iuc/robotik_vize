import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from rk6_demo import komutlar as K  # noqa: E402

TABAN = {'ad': 'yerlesim_1', 'ortam_c': 20.0, 'kup_kenar_m': 0.03,
         'nesneler': [{'ad': 'buz', 'sicaklik_c': -18.0, 'x': -0.11, 'y': -0.24, 'yaw_deg': 0.0},
                      {'ad': 'ocak', 'sicaklik_c': 85.0, 'x': -0.11, 'y': 0.24, 'yaw_deg': 0.0}]}


def test_soru1_varsayilan():
    i = K.soru1_istegi({})
    assert i['yerlesim'] == 'yerlesim_1' and i['seed'] == -1 and i['sensor'] == 'node' and i['pencere']


@pytest.mark.parametrize('istek', [
    {'yerlesim': '../etc/passwd'}, {'yerlesim': 'yerlesim_1; rm -rf ~'}, {'seed': 1.5}, {'seed': True},
    {'seed': 10000}, {'sensor': 'kamera'}, {'sicakliklar': {'buz': 200}}, {'sicakliklar': {'buz': 'x'}},
    {'sicakliklar': {'buz': float('nan')}}, {'pencere': 'evet'}, {'cikar': 'buz'}, [],
])
def test_soru1_gecersiz(istek):
    with pytest.raises(K.GecersizIstek):
        K.soru1_istegi(istek)


def test_ozel_yerlesim_sicaklik_ve_cikarma():
    lay, degisti = K.ozel_yerlesim(TABAN, {'ocak': 45.0}, ['buz'])
    assert degisti and lay['ad'] == 'yerlesim_1_ozel'
    assert [(o['ad'], o['sicaklik_c']) for o in lay['nesneler']] == [('ocak', 45.0)]
    assert TABAN['nesneler'][1]['sicaklik_c'] == 85.0          # taban degismedi
    assert lay['nesneler'][0]['x'] == TABAN['nesneler'][1]['x']  # konum ayni


def test_ozel_yerlesim_degismedi():
    lay, degisti = K.ozel_yerlesim(TABAN, {'ocak': 85.0}, [])
    assert not degisti and lay['ad'] == 'yerlesim_1'


def test_ozel_yerlesim_hatalar():
    with pytest.raises(K.GecersizIstek):
        K.ozel_yerlesim(TABAN, {'yok': 10.0}, [])
    with pytest.raises(K.GecersizIstek):
        K.ozel_yerlesim(TABAN, {}, ['buz', 'ocak'])


def test_soru1_komutu_liste_ve_bayraklar():
    i = K.soru1_istegi({'yerlesim': 'yerlesim_3', 'seed': 7, 'pencere': False, 'kamera': True})
    c = K.soru1_komutu('yerlesim_3', i, '/tmp/x y')
    assert c[:4] == ['ros2', 'launch', 'rk6_thermal', 'thermal_demo.launch.py']
    assert 'gui:=false' in c and 'show_camera:=false' in c and 'seed:=7' in c and 'results_dir:=/tmp/x y' in c


def test_soru2():
    i = K.soru2_istegi({'mod': 'kesif'})
    assert i['kayit'] is False
    c = K.soru2_komutu(i)
    assert 'kesif:=true' in c and not any(a.startswith('kayit:=') for a in c)
    i = K.soru2_istegi({})
    assert i['mod'] == 'elle' and i['kayit'] is True
    c = K.soru2_komutu(i, '/home/u/k')
    assert 'kesif:=false' in c and 'kayit:=/home/u/k' in c
    with pytest.raises(K.GecersizIstek):
        K.soru2_istegi({'mod': 'otomatik'})


def test_surus_sinirlari():
    assert K.surus_istegi({'v': 0.3, 'w': -0.8}) == (0.3, -0.8)
    for d in ({'v': 0.6}, {'w': 2.0}, {'v': 'hizli'}, {'v': float('inf')}):
        with pytest.raises(K.GecersizIstek):
            K.surus_istegi(d)


def test_islem():
    assert K.islem_istegi({'ad': 'turu_bitir', 'hedef': 'rapor'})['hedef'] == 'rapor'
    for d in ({'ad': 'rm'}, {'ad': 'ara_kontrol', 'hedef': '/etc'}, {'ad': 'map_olcum', 'uzerine_yaz': 1}):
        with pytest.raises(K.GecersizIstek):
            K.islem_istegi(d)


def test_rapor_cakismalari(tmp_path):
    assert K.rapor_cakismalari(str(tmp_path / 'yok')) == []
    (tmp_path / 'soru2_kesif_ust_uste.png').write_text('x')
    assert K.rapor_cakismalari(str(tmp_path)) == []
    (tmp_path / 'soru2_elle_harita.pgm').write_text('x')
    (tmp_path / 'soru2_elle_param_haritalar').mkdir()
    assert K.rapor_cakismalari(str(tmp_path)) == ['soru2_elle_harita.pgm', 'soru2_elle_param_haritalar']


def test_depo_kok():
    kok = K.depo_kok(K.__file__)
    assert kok is None or os.path.isdir(os.path.join(kok, 'rapor'))
