"""Rapor ciktilari (ust uste cizim, metrik dosyalari) ve video kartlarinin okuma hizi sayimi testleri."""
import os

import numpy as np
import pytest

from rk6_mapping import layout as L
from rk6_mapping.evaluate import ROWS, main as evaluate_main
from rk6_mapping.map_io import save_map
from rk6_mapping.metrics import save_overlay_png

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORTAM = os.path.join(PKG, 'config', 'ortam.yaml')


def _kusursuz_harita(lay, res=0.05):
    labels, vis = L.ground_truth(lay, res)
    data = np.full(labels.shape, -1, dtype=np.int8)
    data[labels == L.GT_FREE] = 0
    data[vis] = 100
    return data, labels, vis


def test_overlay_png_renk_anahtari_kesilmez(tmp_path):
    """Renk anahtari eksenin saginda; kaydedilen gorselin kenarlarinda bos (beyaz) pay kalmali.
    Eski kayit (bbox_inches olmadan) anahtar kutusunu sag kenarda kesiyordu."""
    image = pytest.importorskip('matplotlib.image')
    lay = L.load_layout(ORTAM)
    data, labels, vis = _kusursuz_harita(lay)
    path = str(tmp_path / 'ust_uste.png')
    save_overlay_png(path, data, labels, vis, 0.05, lay.harita_origin, 'deneme')
    img = image.imread(path)[..., :3]
    assert np.all(img[:, -8:] == 1.0), 'sag kenarda renk anahtari kesik'
    assert np.all(img[:, :8] == 1.0) and np.all(img[:8] == 1.0) and np.all(img[-8:] == 1.0)
    # anahtar gercekten gorselin icinde: sag ceyrekte beyaz olmayan piksel var (kutu, renkler, yazi)
    assert (img[:, -img.shape[1] // 4:] != 1.0).any()


def test_harita_degerlendir_etiket_yansiz_ve_csv_sutunlari_ayni(tmp_path):
    """Bilinmeyen kalan gercek bos hucre basligi neden bildirmez ('golge' demez); CSV sutunlari degismez."""
    lay = L.load_layout(ORTAM)
    data, _labels, _vis = _kusursuz_harita(lay)
    _, yml = save_map(str(tmp_path / 'harita'), data, 0.05, (*lay.harita_origin, 0.0))
    evaluate_main(['--harita', yml, '--ortam', ORTAM, '--cikti', str(tmp_path / 'c')])
    md = (tmp_path / 'c_metrikler.md').read_text(encoding='utf-8')
    basliklar = [s for s in md.splitlines() if s.startswith('## ')]
    assert len(basliklar) == 1
    assert basliklar[0].startswith('## Haritada bilinmeyen kalan gercek bos hucreler')
    assert 'golge' not in md.lower()
    assert 'Toplam: 0 hucre' in md
    baslik = (tmp_path / 'c_metrikler.csv').read_text(encoding='utf-8').splitlines()[0]
    assert baslik == ','.join(['ayar', 'cozunurluk_m'] + [k for k, _ in ROWS])
    assert baslik == (
        'ayar,cozunurluk_m,dogruluk,dengeli_dogruluk,dolu_precision,dolu_recall,dolu_iou,'
        'dolu_precision_tol1,dolu_recall_tol1,bos_precision,bos_recall,bos_iou,kapsama,'
        'bos_alani_m2_harita,bos_alani_m2_gercek,bilinen_hucre,harita_dolu,yanlis_dolu_hucre,'
        'dolu_uzerinde_bos_hucre,dis_bolgede_bilinen,kacirilan_dolu_bos,kacirilan_dolu_bilinmeyen,'
        'gorunur_yari_alti,dolu_recall_yari_alti,gorunur_yari,dolu_recall_yari,gorunur_yari_ustu,'
        'dolu_recall_yari_ustu')


def test_video_okuma_hizi_sayimi():
    """Video kartlarinda sure, okunacak kelime sayisindan hesaplanir: en fazla 3 kelime/s."""
    vk = pytest.importorskip('rk6_mapping.video_kurgu')
    assert vk.OKUMA_HIZI == 3.0
    # sayilar ve birimler sayilir; yalniz isaretten olusan parcalar sayilmaz
    assert vk.kelime_say('Gerçek planla hücre hücre: %99,7 doğru') == 6
    assert vk.kelime_say('duvar hücreleri IoU 0,894 · boş alan IoU 0,996') == 8
    assert vk.kelime_say('Işının geçtiği hücreler (Bresenham): boş, L += −0,4') == 7
    assert vk.kelime_say('0,9988 / 0,8950') == 2
    assert vk.kelime_say('') == 0
    for kelime in (1, 7, 34, 39):
        kare = vk.okuma_karesi(kelime)
        assert kelime * vk.FPS / kare <= vk.OKUMA_HIZI
        assert kelime * vk.FPS / (kare - vk.OKUMA_PAYI - 1) > vk.OKUMA_HIZI   # gereksiz uzatma yok
