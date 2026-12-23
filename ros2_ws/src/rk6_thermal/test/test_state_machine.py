import math

import numpy as np
import pytest

from rk6_thermal.state_machine import GECISLER, KADEME_OLAYI, Durum, Olay, OlcumFiltresi, sonraki

EDGES = [0.0, 15.0, 30.0, 50.0]


def test_at_least_three_states_and_all_reachable():
    assert len(Durum) >= 3
    seen, todo = {Durum.BASLA}, [Durum.BASLA]
    while todo:
        d = todo.pop()
        for (src, _), dst in GECISLER.items():
            if src == d and dst not in seen:
                seen.add(dst)
                todo.append(dst)
    assert seen == set(Durum)


def test_every_nonfinal_state_has_exit():
    for d in Durum:
        if d != Durum.BITTI:
            assert any(src == d for src, _ in GECISLER), d


def test_class_events_lead_to_distinct_reactions():
    tepki = {k: sonraki(Durum.SINIFLANDIR, e) for k, e in KADEME_OLAYI.items()}
    assert tepki['cok_soguk'] == Durum.TEPKI_SOGUK_UYARI
    assert tepki['cok_sicak'] == Durum.TEPKI_SICAK_UYARI
    assert tepki['soguk'] == tepki['ilik'] == tepki['sicak'] == Durum.TEPKI_TASI
    assert tepki['cok_soguk'] != tepki['cok_sicak']


def test_invalid_transition_raises():
    with pytest.raises(ValueError):
        sonraki(Durum.BASLA, Olay.COK_SICAK)


def test_invalid_measurement_path():
    assert sonraki(Durum.DOKUN_OLC, Olay.OLCUM_GECERSIZ) == Durum.GECERSIZ
    assert sonraki(Durum.GECERSIZ, Olay.TEKRAR_DENE) == Durum.YAKLAS
    assert sonraki(Durum.GECERSIZ, Olay.ATLA) == Durum.SEC


def feed(f, temps, valid=True, t0=0.0, dt=0.05):
    t = t0
    for v in temps:
        f.ekle(t, v, valid)
        t += dt
    return t - dt


def test_invalid_samples_never_decide():
    f = OlcumFiltresi(EDGES)
    t = feed(f, [85.0] * 60, valid=False)
    assert f.karar(t) is None and f.n_gecersiz == 60 and not f.oturdu(t)


def test_noisy_settled_reading_classified():
    rng = np.random.default_rng(0)
    f = OlcumFiltresi(EDGES, ortam_c=20.0, temas_kaybi=0.0)
    # iki parmak ortalamasinin gercekci gurultusu ~0.05 C (0.5 LSB Gauss + nicemleme, 40 C'de 0.11 C/LSB)
    t = feed(f, 39.25 + rng.normal(0, 0.05, 60))
    assert f.oturdu(t)
    lv, m, sinirda, raw, span = f.karar(t)
    assert lv == 3 and abs(m - 39.25) < 0.15 and not sinirda and span == 0.5


def test_not_settled_while_rising():
    f = OlcumFiltresi(EDGES)
    t = feed(f, [20 + 3 * i * 0.05 for i in range(40)])          # 3 C/s artis
    assert not f.oturdu(t)


def test_min_contact_time():
    f = OlcumFiltresi(EDGES, min_temas_s=1.0)
    t = feed(f, [25.0] * 10)            # 0.45 s
    assert not f.oturdu(t)


def test_contact_loss_correction():
    # temasta okuma ortama dogru k = 0.0375 kadar sapar: 51.5 C nesne -> 50.32 C okuma
    f = OlcumFiltresi(EDGES, ortam_c=20.0, temas_kaybi=0.0375)
    raw = 20.0 + (51.5 - 20.0) * (1 - 0.0375)
    assert abs(f.duzelt(raw) - 51.5) < 1e-9
    t = feed(f, [raw] * 40)
    lv, m, _, r, _ = f.karar(t)
    assert lv == 4 and abs(m - 51.5) < 1e-6 and abs(r - raw) < 1e-9     # cok sicak (eskiden: sicak)
    g = OlcumFiltresi(EDGES, ortam_c=20.0, temas_kaybi=0.0375)         # soguk tarafta da
    t = feed(g, [20.0 + (-1.0 - 20.0) * (1 - 0.0375)] * 40)
    assert g.karar(t)[0] == 0


def test_transient_does_not_bias_decision():
    """Denetim bulgusu: histerezis isil gecis sirasinda baslarsa ortamdan gelen gecis karari ortam
    tarafinda tutuyordu (30.5 C -> ilik). Karar artik yalniz oturmus ortalamadan verilir."""
    f = OlcumFiltresi(EDGES, sinir_bandi_c=0.5, temas_kaybi=0.0)
    trans = [30.6 - 10.6 * math.exp(-k * 0.05 / 0.15) for k in range(20)]   # 20 -> 30.6, tau 0.15 s
    t = feed(f, trans + [30.6] * 40)
    lv, m, sinirda, _, _ = f.karar(t)
    assert lv == 3 and abs(m - 30.6) < 1e-6 and not sinirda


def test_near_edge_extends_window():
    rng = np.random.default_rng(3)
    f = OlcumFiltresi(EDGES, sinir_bandi_c=0.5, temas_kaybi=0.0, uzun_pencere_s=2.0)
    vals = 30.2 + rng.normal(0, 0.15, 120)
    t, n = 0.0, 0
    while True:
        f.ekle(t, vals[n], True)
        if f.oturdu(t) and not f.uzat_gerekli(t):
            break
        t += 0.05
        n += 1
    assert f.t_oturma is not None and t - f.t_oturma >= 2.0 - 1e-9     # sinirda: 2 s daha olculdu
    lv, m, sinirda, _, span = f.karar(t)
    assert sinirda and span == 2.0 and lv == 3
    # sinirdan uzak nesnede uzatma yok
    g = OlcumFiltresi(EDGES, sinir_bandi_c=0.5, temas_kaybi=0.0)
    t = feed(g, [40.0] * 30)
    assert g.oturdu(t) and not g.uzat_gerekli(t) and g.karar(t)[4] == 0.5


def test_new_filter_per_object():
    # yeni nesne = yeni filtre: onceki olcum tasinmaz
    f = OlcumFiltresi(EDGES, temas_kaybi=0.0)
    feed(f, [80.0] * 40)
    g = OlcumFiltresi(EDGES, temas_kaybi=0.0)
    t = feed(g, [10.0] * 40)
    assert g.karar(t)[0] == 1


def test_live_level_hysteresis_does_not_flip_at_edge():
    """Canli kademe (thermal_monitor): sinirda +-0.3 C gurultu kademeyi titretmez."""
    from rk6_thermal.levels import classify_hysteresis
    rng = np.random.default_rng(3)
    lv, seen = 2, set()
    for v in 29.9 + rng.normal(0, 0.15, 400):
        lv = classify_hysteresis(v, EDGES, lv, 0.5)
        seen.add(lv)
    assert seen == {2}


def test_settle_time_recorded_between_samples():
    """Karar dongusu oturmayi iki ornek arasinda gorebilir: t_oturma yine kaydedilmeli ki sinira
    yakin tahminde olcum uzatilsin (Gazebo kosusunda bulunan hata)."""
    f = OlcumFiltresi(EDGES, sinir_bandi_c=0.5, temas_kaybi=0.0, min_temas_s=1.0)
    t = feed(f, [30.2] * 20)            # son ornek 0.95 s: henuz min_temas_s dolmadi
    assert f.t_oturma is None
    assert f.oturdu(t + 0.07) and f.t_oturma == pytest.approx(t + 0.07)
    assert f.uzat_gerekli(t + 0.07)     # sinirda: uzatma basliyor
