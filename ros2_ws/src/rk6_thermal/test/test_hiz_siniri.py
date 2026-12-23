"""Eklem hiz siniri payi (rk6_thermal/hiz_siniri.py): komut tepe hizi hesabi ve sure uzatma.
Sayilar 2026-12-14 kayitlarindan: soguk uyari pozuna donus 3.004 rad / 3.004 s -> komut tepe hizi
1.500 rad/s; 15 ms'lik guncelleme araliginda adim 0.0225 rad > limit 0.02 rad (out of limits)."""
import os

import pytest
import yaml

from rk6_thermal.hiz_siniri import (DurmaIzleyici, HizSinirliKol, ZamanAsimliIstemci, dayanilan_oran,
                                    duvar_zaman_asimi, komut_tepe_hizi, sinirli_sureler,
                                    tolere_aralik_s)

HIZ_SINIRI = 2.0        # rk6.urdf.xacro vel_lim [rad/s]
PERIYOT = 0.01          # controller_manager update_rate 100 Hz
CONFIG = os.path.join(os.path.dirname(__file__), '..', 'config', 'sicaklik_kademeleri.yaml')


def test_single_point_peak_is_one_and_half_times_average():
    q0 = [-2.004, 0.5, 0.9, 0.0, 0.2, 0.0]
    q1 = [1.0, 0.3, 0.6, 0.0, 0.7, 0.0]
    assert komut_tepe_hizi(q0, [q1], [3.004]) == pytest.approx(1.5, abs=1e-3)


def test_multi_point_peak_is_fastest_segment():
    q0 = [0.0, 0.0]
    pts = [[0.1, 0.0], [0.4, 0.1], [0.5, 0.1]]
    assert komut_tepe_hizi(q0, pts, [0.5, 1.0, 1.5]) == pytest.approx(0.6)     # 0.3 rad / 0.5 s


def test_old_timing_overflowed_with_measured_update_gap():
    """Duzeltmeden onceki sure (3.004 s) ile olculen 15 ms'lik aralik limiti asiyordu."""
    tepe = komut_tepe_hizi([-2.004], [[1.0]], [3.004])
    assert tepe * 0.015 > HIZ_SINIRI * PERIYOT
    assert tolere_aralik_s(tepe, HIZ_SINIRI, PERIYOT) < 0.015


def test_times_stretched_to_peak_limit():
    q0, q1 = [-2.004, 0.0], [1.0, 0.0]
    times, olcek = sinirli_sureler(q0, [q1], [3.004], 0.8)
    assert olcek == pytest.approx(1.875, abs=1e-3)
    assert komut_tepe_hizi(q0, [q1], times) == pytest.approx(0.8)
    # limit artik ancak 25 ms'den uzun aralikta asilir (olculen en uzun aralik 19 ms)
    assert komut_tepe_hizi(q0, [q1], times) * 0.019 < HIZ_SINIRI * PERIYOT
    assert tolere_aralik_s(0.8, HIZ_SINIRI, PERIYOT) == pytest.approx(0.025)


def test_multi_point_times_scaled_uniformly():
    q0 = [0.0]
    pts = [[0.2], [0.8], [1.0]]
    times, olcek = sinirli_sureler(q0, pts, [0.5, 1.0, 1.5], 0.6)       # tepe 1.2 rad/s -> 2 kat
    assert olcek == pytest.approx(2.0)
    assert times == pytest.approx([1.0, 2.0, 3.0])


def test_slow_move_is_not_changed():
    times, olcek = sinirli_sureler([0.0, 0.0], [[0.5, -0.2]], [3.0], 0.8)
    assert olcek == 1.0 and times == [3.0]


@pytest.mark.parametrize('pts, times', [([], []), ([[1.0]], [1.0, 2.0]), ([[1.0], [2.0]], [1.0, 1.0]),
                                        ([[1.0]], [0.0])])
def test_bad_trajectory_rejected(pts, times):
    with pytest.raises(ValueError):
        komut_tepe_hizi([0.0], pts, times)


def test_bad_limit_rejected():
    with pytest.raises(ValueError):
        sinirli_sureler([0.0], [[1.0]], [1.0], 0.0)


class _SahteIstemci:
    """sonuclar: sirayla dondurulecek (basari, mesaj) ciftleri; bitince hep (True, 'OK')."""

    def __init__(self, sonuclar=()):
        self.cagri = []
        self.sonuclar = list(sonuclar)

    def wait_for_server(self, timeout_s=30.0):
        return ('hazir', timeout_s)

    def move_path(self, points, times, timeout_s=None):
        self.cagri.append((points, list(times), timeout_s))
        return self.sonuclar.pop(0) if self.sonuclar else (True, 'OK')


def test_wrapper_stretches_and_delegates():
    ist, durum = _SahteIstemci(), {'q': None, 'sinir': 0.8}
    kol = HizSinirliKol(ist, lambda: durum['q'], lambda: durum['sinir'])
    assert kol.wait_for_server(5.0) == ('hazir', 5.0)
    # baslangic bilinmiyorsa sure degismez
    assert kol.move([1.0, 0.0], 1.0) == (True, 'OK')
    assert ist.cagri[-1] == ([[1.0, 0.0]], [1.0], None) and kol.son_olcek == 1.0
    # tek nokta: 2.0 rad, 2.0 s -> tepe 1.5 rad/s -> 0.8'e indirilir (3.75 s)
    durum['q'] = [-1.0, 0.0]
    kol.move([1.0, 0.0], 2.0, timeout_s=9.0)
    assert ist.cagri[-1][1] == pytest.approx([3.75]) and ist.cagri[-1][2] == 9.0
    assert kol.son_olcek == pytest.approx(1.875)
    # hizli tepki siniri (1.0 rad/s): ayni hareket 3.0 s
    durum['sinir'] = 1.0
    kol.move([1.0, 0.0], 2.0)
    assert ist.cagri[-1][1] == pytest.approx([3.0])
    # cok noktali yol: noktalar aynen iletilir, sureler ayni oranla uzar
    durum['q'] = [0.0, 0.0]
    pts = [[0.5, 0.0], [1.0, 0.0]]
    kol.move_path(pts, [0.25, 0.5])
    assert ist.cagri[-1][0] is pts and ist.cagri[-1][1] == pytest.approx([0.5, 1.0])
    # yavas hareket: degismez
    kol.move([1.0, 0.1], 3.0)
    assert ist.cagri[-1][1] == [3.0] and kol.son_olcek == 1.0


def test_configured_limits_leave_margin():
    """config/sicaklik_kademeleri.yaml: iki sinir da en az iki nominal periyotluk (20 ms) guncelleme
    araligina dayanmali; hizli tepki siniri normalden kucuk olmamali."""
    with open(CONFIG, encoding='utf-8') as f:
        prm = yaml.safe_load(f)['/**']['ros__parameters']
    normal, hizli = prm['joint_peak_speed_max'], prm['fast_joint_peak_speed_max']
    assert 0.0 < normal <= hizli
    assert tolere_aralik_s(hizli, HIZ_SINIRI, PERIYOT) >= 2 * PERIYOT - 1e-12
    assert tolere_aralik_s(normal, HIZ_SINIRI, PERIYOT) >= 2.5 * PERIYOT - 1e-12


# ---------------- zaman asimi (simulasyon hizindan bagimsiz taban oran) ----------------
def test_wall_timeout_uses_floor_rate_not_measured_rate():
    """Video kaydinda (2026-12-14) 5.63 s'lik uyari pozu hareketi 0.221 oranla 25.5 s surdu; eski
    kural (sure + 15 s = 20.63 s) iptal etti. Yeni kural: sure / 0.1 + 15 s."""
    sure, oran = 5.63, 0.221
    assert sure / oran > sure + 15.0                         # eski kural: zaman asimi
    assert duvar_zaman_asimi(sure, 0.1, 15.0) == pytest.approx(71.3)
    assert sure / oran < duvar_zaman_asimi(sure, 0.1, 15.0)  # yeni kural: biter
    # taban oranda bile her hareket biter; sabit pay yuzunden dayanilan oran tabandan da dusuk
    for t in (0.6, 1.5, 3.0, 5.63, 30.0):
        assert t / 0.1 < duvar_zaman_asimi(t, 0.1, 15.0)
        assert dayanilan_oran(t, 0.1, 15.0) < 0.1
    assert dayanilan_oran(5.63, 0.1, 15.0) == pytest.approx(0.079, abs=5e-4)
    assert dayanilan_oran(1.5, 0.1, 15.0) == pytest.approx(0.05)


def test_wall_timeout_with_rate_one_is_old_rule():
    assert duvar_zaman_asimi(5.63, 1.0, 15.0) == pytest.approx(20.63)


@pytest.mark.parametrize('oran, pay', [(0.0, 15.0), (-0.1, 15.0), (1.5, 15.0), (0.1, -1.0)])
def test_bad_timeout_rule_rejected(oran, pay):
    with pytest.raises(ValueError):
        duvar_zaman_asimi(3.0, oran, pay)


def test_arm_wrapper_supplies_timeout_from_stretched_duration():
    ist = _SahteIstemci()
    kol = HizSinirliKol(ist, lambda: [-1.0, 0.0], lambda: 0.8, lambda t: duvar_zaman_asimi(t, 0.1, 15.0))
    kol.move([1.0, 0.0], 2.0)                                 # 2.0 s -> 3.75 s'ye uzar
    assert ist.cagri[-1][1] == pytest.approx([3.75])
    assert ist.cagri[-1][2] == pytest.approx(52.5) and kol.son_zaman_asimi == pytest.approx(52.5)
    kol.move_path([[0.0, 0.0], [1.0, 0.0]], [2.0, 4.0])      # cok nokta: son surenin zaman asimi
    assert ist.cagri[-1][2] == pytest.approx(55.0)
    kol.move([1.0, 0.0], 2.0, timeout_s=9.0)                  # acik verilen zaman asimi korunur
    assert ist.cagri[-1][2] == 9.0
    assert kol.en_uzun_sure == pytest.approx(4.0)


def test_gripper_wrapper_supplies_timeout_and_keeps_times():
    ist = _SahteIstemci([(True, 'OK'), (False, 'sonuc zaman asimi')])
    grip = ZamanAsimliIstemci(ist, lambda t: duvar_zaman_asimi(t, 0.1, 15.0))
    assert grip.wait_for_server(5.0) == ('hazir', 5.0)
    assert grip.move([0.0235, 0.0235], 1.5) == (True, 'OK')
    assert ist.cagri[-1] == ([[0.0235, 0.0235]], [1.5], pytest.approx(30.0))
    assert grip.son_basarili is True
    assert grip.move([0.006, 0.006], 1.0) == (False, 'sonuc zaman asimi')
    assert grip.son_basarili is False                         # geri cagri yok: yalniz isaretlenir
    assert ZamanAsimliIstemci(_SahteIstemci()).move([0.0], 1.0) == (True, 'OK')   # kural yok: None iletilir


# ---------------- bayat eklem durumu (basarisiz hareketten sonra tazeleme) ----------------
def test_failed_move_refreshes_start_and_next_trajectory_is_stretched_from_real_position():
    """Video kaydindaki hata (2026-12-14): uyari pozu hareketi (J1 -2.004 -> 1.0) yolun ortasinda
    iptal edildi; hareket kodu self.q'yu yalniz basarida guncelledigi icin sonraki yorunge eski
    konumdan (-2.004) planlandi, sure uzatilmadi, komut 2.4-2.8 rad sicradi."""
    planlanan = [-2.004, 0.5]       # hareketin basladigi yer (hareket kodunun bildigi)
    gercek = [0.783, 0.35]          # iptal aninda kolun gercekte durdugu yer
    durum = {'q': planlanan, 'tazeleme': []}

    def tazele(msg):                # thermal_pick.kol_hareketi_basarisiz'in yaptigi
        durum['tazeleme'].append(msg)
        durum['q'] = gercek

    ist = _SahteIstemci([(False, 'sonuc zaman asimi')])
    kol = HizSinirliKol(ist, lambda: durum['q'], lambda: 0.8, basarisiz=tazele)
    assert kol.move([1.0, 0.3], 3.004) == (False, 'sonuc zaman asimi')
    assert durum['tazeleme'] == ['sonuc zaman asimi'] and kol.son_basarili is False
    # kurtarma hareketi: eski konuma yakin bir hedef, kisa sure (dogrusal inis gibi)
    hedef, sure = [-2.004, 0.6], 2.0
    kol.move(hedef, sure)
    yeni_sure = ist.cagri[-1][1][0]
    assert kol.son_basarili is True and len(durum['tazeleme']) == 1      # basarida cagrilmaz
    # gercek konumdan hesaplanir: 2.787 rad yol -> tepe 0.8 rad/s icin 5.23 s
    assert yeni_sure == pytest.approx(1.5 * 2.787 / 0.8, abs=1e-3)
    assert komut_tepe_hizi(gercek, [hedef], [yeni_sure]) == pytest.approx(0.8)
    # tazeleme olmasaydi: eski konumdan yol 0.1 rad, sure uzamaz, gercek tepe hiz siniri asar
    eski_sure, _ = sinirli_sureler(planlanan, [hedef], [sure], 0.8)
    assert eski_sure == [sure]
    assert komut_tepe_hizi(gercek, [hedef], eski_sure) > HIZ_SINIRI


def test_refresh_called_for_every_kind_of_failure_and_path_moves():
    mesajlar = ['goal reddedildi', 'error_code=-4 PATH_TOLERANCE_VIOLATED', 'goal gonderilemedi (zaman asimi)']
    ist = _SahteIstemci([(False, m) for m in mesajlar])
    gelen = []
    kol = HizSinirliKol(ist, lambda: [0.0], lambda: 0.8, basarisiz=gelen.append)
    kol.move([0.1], 1.0)
    kol.move_path([[0.1], [0.2]], [1.0, 2.0])
    kol.move([0.1], 1.0)
    assert gelen == mesajlar
    kol.move([0.1], 1.0)
    assert gelen == mesajlar and kol.son_basarili is True


def test_stop_watcher_needs_consecutive_calm_samples_after_start():
    izl = DurmaIzleyici(0.02, 3, t_baslangic=10.0)
    assert izl.ekle(9.99, [0.0] * 6) is False and izl.ornek == 0     # iptalden eski ornek sayilmaz
    assert izl.ekle(10.00, [0.44, 0, 0, 0, 0, 0]) is False           # kol hala donuyor
    assert izl.ekle(10.01, [0.01, 0, 0, 0, 0, 0]) is False
    assert izl.ekle(10.02, [0.0, 0, -0.019, 0, 0, 0]) is False
    assert izl.ekle(10.03, [0.0, 0, -0.03, 0, 0, 0]) is False        # yeniden hareket: sayac sifirlanir
    assert izl.sakin == 0 and izl.son_hiz == pytest.approx(0.03)
    for k in range(2):
        assert izl.ekle(10.04 + 0.01 * k, [0.001] * 6) is False
    assert izl.ekle(10.06, [0.001] * 6) is True and izl.durdu and izl.ornek == 7


@pytest.mark.parametrize('esik, n', [(0.0, 3), (0.02, 0)])
def test_bad_stop_watcher_rejected(esik, n):
    with pytest.raises(ValueError):
        DurmaIzleyici(esik, n)


def test_configured_timeout_rule_is_valid_and_below_measured_rate():
    """config: taban oran, video kaydinda olculen 0.22'nin altinda olmali (orana gore ayarlanmis
    degil, payli); kural gecerli olmali."""
    with open(CONFIG, encoding='utf-8') as f:
        prm = yaml.safe_load(f)['/**']['ros__parameters']
    oran, pay = prm['min_sim_rate'], prm['move_timeout_margin_s']
    assert duvar_zaman_asimi(5.63, oran, pay) > 5.63 / 0.221
    assert oran <= 0.22 / 2
