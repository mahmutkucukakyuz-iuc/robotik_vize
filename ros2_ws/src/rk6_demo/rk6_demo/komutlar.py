"""Demo panelinin ROS'suz kismi: sayfadan gelen istegin dogrulanmasi ve calistirilacak komutlarin listesi.

Sayfadan gelen hicbir deger kabuga (shell) gitmez: komutlar liste olarak kurulur, yalniz beyaz listedeki
secenekler kabul edilir, sayilar sinirlanir. Bu modul ROS gerektirmez (birim testleri: test/test_komutlar.py).
"""
import math
import os
import re

YERLESIMLER = ('yerlesim_1', 'yerlesim_2', 'yerlesim_3', 'yerlesim_4', 'yerlesim_5')
SENSORLER = ('node', 'gazebo')
SORU2_MODLARI = ('elle', 'nokta', 'kesif')    # nokta: haritadan secilen noktaya gitme (ek ozellik)
# Kup sicakligi icin kabul edilen aralik [C]: denenmis yerlesimlerdeki uclar (-22 ve 95 C) ile ayni bolge.
SICAKLIK_MIN, SICAKLIK_MAX = -25.0, 95.0
# Elle surus sinirlari: robot 0.32 m, kapilar 1.2 m (rk6_mapping/README.md); teleop varsayilani 0.3 / 0.8
V_MAX, W_MAX = 0.5, 1.5


class GecersizIstek(ValueError):
    """Sayfadan gelen istek kabul edilmedi (mesaj sayfada gosterilir)."""


def _bool(v, ad):
    if isinstance(v, bool):
        return v
    raise GecersizIstek(f'{ad}: true/false olmali')


def _sayi(v, ad, alt, ust):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise GecersizIstek(f'{ad}: sayi olmali')
    if not (alt <= v <= ust):
        raise GecersizIstek(f'{ad}: {alt} ile {ust} arasinda olmali (gelen {v})')
    return float(v)


def soru1_istegi(d):
    """{'yerlesim', 'seed', 'sensor', 'pencere', 'kamera', 'sicakliklar': {ad: C} | None, 'cikar': [ad]}"""
    if not isinstance(d, dict):
        raise GecersizIstek('istek bir nesne olmali')
    yer = d.get('yerlesim', 'yerlesim_1')
    if yer not in YERLESIMLER:
        raise GecersizIstek(f'yerlesim: {", ".join(YERLESIMLER)} olmali')
    seed = d.get('seed', -1)
    if isinstance(seed, bool) or not isinstance(seed, int) or not (-1 <= seed <= 9999):
        raise GecersizIstek('seed: -1 (sabit konum) ya da 0..9999 olmali')
    sensor = d.get('sensor', 'node')
    if sensor not in SENSORLER:
        raise GecersizIstek('sensor: node ya da gazebo olmali')
    sic = d.get('sicakliklar') or {}
    if not isinstance(sic, dict):
        raise GecersizIstek('sicakliklar: {kup adi: sicaklik} olmali')
    sic = {str(k): _sayi(v, f'{k} sicakligi', SICAKLIK_MIN, SICAKLIK_MAX) for k, v in sic.items()}
    cikar = d.get('cikar') or []
    if not isinstance(cikar, list) or not all(isinstance(x, str) for x in cikar):
        raise GecersizIstek('cikar: kup adlari listesi olmali')
    return {'yerlesim': yer, 'seed': seed, 'sensor': sensor, 'sicakliklar': sic, 'cikar': list(cikar),
            'pencere': _bool(d.get('pencere', True), 'pencere'), 'kamera': _bool(d.get('kamera', True), 'kamera')}


def ozel_yerlesim(taban, sicakliklar, cikar):
    """Taban yerlesimin kopyasi: konumlar ayni, sicakliklar degisebilir, bazi kupler cikarilabilir.
    taban: rk6_thermal.layout.load ciktisi. Konum degismedigi icin erisim ve aralik kurallari korunur."""
    adlar = [o['ad'] for o in taban['nesneler']]
    bilinmeyen = sorted((set(sicakliklar) | set(cikar)) - set(adlar))
    if bilinmeyen:
        raise GecersizIstek(f'yerlesimde olmayan kup: {", ".join(bilinmeyen)}')
    nes = []
    for o in taban['nesneler']:
        if o['ad'] in cikar:
            continue
        o = dict(o)
        if o['ad'] in sicakliklar:
            o['sicaklik_c'] = sicakliklar[o['ad']]
        nes.append(o)
    if not nes:
        raise GecersizIstek('en az bir kup kalmali')
    degisti = bool(cikar) or any(sicakliklar.get(o['ad'], o['sicaklik_c']) != o['sicaklik_c']
                                 for o in taban['nesneler'])
    out = dict(taban, nesneler=nes)
    if degisti:
        out['ad'] = taban['ad'] + '_ozel'
    return out, degisti


def soru1_komutu(yerlesim_arg, istek, sonuc_dizini):
    pencere = istek['pencere']
    return ['ros2', 'launch', 'rk6_thermal', 'thermal_demo.launch.py',
            f'layout:={yerlesim_arg}', f'seed:={istek["seed"]}', f'sensor_source:={istek["sensor"]}',
            f'gui:={"true" if pencere else "false"}',
            f'show_camera:={"true" if (pencere and istek["kamera"]) else "false"}',
            f'results_dir:={sonuc_dizini}']


def soru2_istegi(d):
    """{'mod': 'elle'|'nokta'|'kesif', 'pencere': bool, 'rviz': bool, 'kayit': bool}"""
    if not isinstance(d, dict):
        raise GecersizIstek('istek bir nesne olmali')
    mod = d.get('mod', 'elle')
    if mod not in SORU2_MODLARI:
        raise GecersizIstek('mod: elle, nokta ya da kesif olmali')
    return {'mod': mod, 'pencere': _bool(d.get('pencere', True), 'pencere'),
            'rviz': _bool(d.get('rviz', True), 'rviz'), 'kayit': _bool(d.get('kayit', mod != 'kesif'), 'kayit')}


def soru2_komutu(istek, kayit_dizini=None, harita_dosyasi=None):
    cmd = ['ros2', 'launch', 'rk6_mapping', 'haritalama.launch.py',
           f'gui:={"true" if istek["pencere"] else "false"}', f'rviz:={"true" if istek["rviz"] else "false"}',
           f'kesif:={"true" if istek["mod"] == "kesif" else "false"}']
    if kayit_dizini:
        cmd.append(f'kayit:={kayit_dizini}')
    return cmd


def surus_istegi(d):
    if not isinstance(d, dict):
        raise GecersizIstek('istek bir nesne olmali')
    return _sayi(d.get('v', 0.0), 'v', -V_MAX, V_MAX), _sayi(d.get('w', 0.0), 'w', -W_MAX, W_MAX)


def hedef_istegi(d):
    """{'x', 'y': harita cercevesinde [m], 'v': en yuksek hiz} ya da {'iptal': true}"""
    if not isinstance(d, dict):
        raise GecersizIstek('istek bir nesne olmali')
    if _bool(d.get('iptal', False), 'iptal'):
        return {'iptal': True}
    return {'iptal': False, 'x': _sayi(d.get('x'), 'x', -100, 100), 'y': _sayi(d.get('y'), 'y', -100, 100),
            'v': _sayi(d.get('v', 0.3), 'v', 0.1, V_MAX)}


ISLEMLER = ('ara_kontrol', 'map_olcum', 'turu_bitir')


def islem_istegi(d):
    if not isinstance(d, dict):
        raise GecersizIstek('istek bir nesne olmali')
    ad = d.get('ad')
    if ad not in ISLEMLER:
        raise GecersizIstek(f'islem: {", ".join(ISLEMLER)} olmali')
    hedef = d.get('hedef', 'deneme')
    if hedef not in ('deneme', 'rapor'):
        raise GecersizIstek('hedef: deneme ya da rapor olmali')
    return {'ad': ad, 'hedef': hedef, 'uzerine_yaz': _bool(d.get('uzerine_yaz', False), 'uzerine_yaz')}


RAPOR_ONEKLERI = ('soru2_elle_harita', 'soru2_elle', 'soru2_elle_param')


def rapor_cakismalari(sonuc_dizini):
    """rapor/sonuclar altinda elle surus ciktisi zaten var mi (uzerine yazmadan once sorulur)."""
    if not os.path.isdir(sonuc_dizini):
        return []
    return sorted(f for f in os.listdir(sonuc_dizini) if re.match(r'soru2_elle(_|\.)', f))


def depo_kok(dosya):
    """Panel kaynak klasorunden depo kokunu bul (symlink kurulumda gercek yol: .../ros2_ws/src/rk6_demo/rk6_demo)."""
    p = os.path.dirname(os.path.realpath(dosya))
    for _ in range(6):
        if os.path.isdir(os.path.join(p, 'rapor')) and os.path.isdir(os.path.join(p, 'ros2_ws')):
            return p
        p = os.path.dirname(p)
    return None
