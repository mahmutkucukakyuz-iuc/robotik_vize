#!/usr/bin/env python3
"""Soru 1 karar mekanizmasi: durum makinesi + gurultuye dayanikli olcum filtresi (ROS'tan bagimsiz).

thermal_pick node'u bu modulu kullanir; durum diyagrami (rapor/sonuclar/soru1_durum_diyagrami.*)
de GECISLER tablosundan uretilir (durum_diyagrami.py), boylece kod ile diyagram ayrismaz.

Durumlar (Durum) ve olaylar (Olay) asagida. Her durumun isleyicisi bir Olay dondurur; bir sonraki
durum yalnizca GECISLER tablosundan okunur (tabloda olmayan gecis = programlama hatasi, ValueError).

Gurultu dayanikliligi ve karar (OlcumFiltresi):
  1. iki parmak ortalamasi (thermal_monitor): bagimsiz ADC gurultusu sqrt(2) kat azalir
  2. gecerlilik kapisi: yalniz iki parmak da temas ederken (d <= 1.5 mm) gelen ornekler kullanilir
  3. kayan pencere ortalamasi (pencere_s, varsayilan 0.5 s = 10 ornek): gurultu ~sqrt(10) kat azalir
  4. oturma kosulu: penceredeki egim |dT/dt| < oturma_hizi (0.15 C/s), en az min_temas_s (1 s)
     temastan sonra; isil gecis bitmeden karar verilmez (gecis sirasindaki ornekler karari etkilemez)
  5. temas kaybi duzeltmesi (kalibrasyon): temasli sensor dengede nesne sicakligina tam ulasmaz,
     ortama dogru sabit bir oranda sapar: T_okuma = T_ort + (1 - k)(T_nesne - T_ort),
     k = tau_temas / tau_ortam (0.15 / 4 = 0.0375). Karar, ters cevrilmis tahminle verilir:
     T_nesne ~ T_ort + (T_okuma - T_ort) / (1 - k). T_ort: gorev basinda (hicbir nesneye
     dokunmadan) olculen oda sicakligi.
  6. kademe, OTURMUS ve duzeltilmis ortalamadan classify() ile bulunur. Isil gecis sirasindaki
     ornekler karara girmez (gecis hep ortamdan geldigi icin karari ortam tarafina cekerdi).
  7. esik etrafinda histerezis/belirsizlik bandi (0.5 C): oturmus tahmin bir sinira bu banttan
     yakinsa tek 0.5 s'lik ortalamaya guvenilmez; olcum uzatilir (uzun_pencere_s = 2 s ortalama,
     gurultu ~2 kat daha az) ve karar bu uzun ortalamayla verilir. Canli kademe yayininda
     (thermal_monitor /gripper_temperature/level) klasik histerezis kullanilir: kademe, sinir
     0.5 C asilmadikca degismez (titreme olmaz).
  Her nesnede yeni filtre olusturulur (onceki nesnenin olcumu tasinmaz).
"""
import math
from enum import Enum

import numpy as np

from rk6_thermal.levels import classify


class Durum(Enum):
    BASLA = 'BASLA'                        # joint_states / kontrolculer bekleniyor
    SEC = 'SEC'                            # siradaki nesneyi sec
    YAKLAS = 'YAKLAS'                      # nesnenin ustune git, parmaklar acik yanina in
    DOKUN_OLC = 'DOKUN_OLC'                # gripper'i kapat, gecerli olcum topla, oturmasini bekle
    GECERSIZ = 'GECERSIZ'                  # algilama alaninda nesne yok / temas yok: olcum gecersiz
    SINIFLANDIR = 'SINIFLANDIR'            # ortalama + histerezisle kademe
    TEPKI_TASI = 'TEPKI_TASI'              # soguk / ilik / sicak: kendi bolgesine tasi (sicak hizli)
    TEPKI_SOGUK_UYARI = 'TEPKI_SOGUK_UYARI'  # cok soguk: birak, kol SOLA "soguk uyari" pozuna, uyari
    TEPKI_SICAK_UYARI = 'TEPKI_SICAK_UYARI'  # cok sicak: birak, HIZLA geri cekil, SAGA "sicak uyari", uyari
    HATA = 'HATA'                          # hareket/IK hatasi: nesneyi guvenle birak, sonrakine gec
    EVE_DON = 'EVE_DON'                    # home pozu
    BITTI = 'BITTI'                        # son durum: sonuclar yazildi


class Olay(Enum):
    HAZIR = 'hazir'
    HAZIR_DEGIL = 'hazir_degil'
    NESNE_VAR = 'nesne_var'
    NESNE_KALMADI = 'nesne_kalmadi'
    YAKLASILDI = 'yaklasildi'
    OLCUM_GECERLI = 'olcum_gecerli'
    OLCUM_GECERSIZ = 'olcum_gecersiz'
    TEKRAR_DENE = 'tekrar_dene'
    ATLA = 'atla'
    COK_SOGUK = 'cok_soguk'
    SOGUK = 'soguk'
    ILIK = 'ilik'
    SICAK = 'sicak'
    COK_SICAK = 'cok_sicak'
    TEPKI_BITTI = 'tepki_bitti'
    HAREKET_HATASI = 'hareket_hatasi'
    EVDE = 'evde'


D, O = Durum, Olay
# (durum, olay) -> sonraki durum
GECISLER = {
    (D.BASLA, O.HAZIR): D.SEC,
    (D.BASLA, O.HAZIR_DEGIL): D.BITTI,
    (D.SEC, O.NESNE_VAR): D.YAKLAS,
    (D.SEC, O.NESNE_KALMADI): D.EVE_DON,
    (D.YAKLAS, O.YAKLASILDI): D.DOKUN_OLC,
    (D.YAKLAS, O.HAREKET_HATASI): D.HATA,
    (D.DOKUN_OLC, O.OLCUM_GECERLI): D.SINIFLANDIR,
    (D.DOKUN_OLC, O.OLCUM_GECERSIZ): D.GECERSIZ,
    (D.DOKUN_OLC, O.HAREKET_HATASI): D.HATA,
    (D.GECERSIZ, O.TEKRAR_DENE): D.YAKLAS,
    (D.GECERSIZ, O.ATLA): D.SEC,
    (D.SINIFLANDIR, O.COK_SOGUK): D.TEPKI_SOGUK_UYARI,
    (D.SINIFLANDIR, O.SOGUK): D.TEPKI_TASI,
    (D.SINIFLANDIR, O.ILIK): D.TEPKI_TASI,
    (D.SINIFLANDIR, O.SICAK): D.TEPKI_TASI,
    (D.SINIFLANDIR, O.COK_SICAK): D.TEPKI_SICAK_UYARI,
    (D.TEPKI_TASI, O.TEPKI_BITTI): D.SEC,
    (D.TEPKI_TASI, O.HAREKET_HATASI): D.HATA,
    (D.TEPKI_SOGUK_UYARI, O.TEPKI_BITTI): D.SEC,
    (D.TEPKI_SOGUK_UYARI, O.HAREKET_HATASI): D.HATA,
    (D.TEPKI_SICAK_UYARI, O.TEPKI_BITTI): D.SEC,
    (D.TEPKI_SICAK_UYARI, O.HAREKET_HATASI): D.HATA,
    (D.HATA, O.ATLA): D.SEC,
    (D.EVE_DON, O.EVDE): D.BITTI,
}

# Kademe adi -> siniflandirma olayi (config'teki level_names ile ayni sira)
KADEME_OLAYI = {'cok_soguk': O.COK_SOGUK, 'soguk': O.SOGUK, 'ilik': O.ILIK, 'sicak': O.SICAK,
                'cok_sicak': O.COK_SICAK}

# Diyagram icin kisa aciklamalar
DURUM_ACIKLAMA = {
    D.BASLA: 'kontrolculer bekleniyor',
    D.SEC: 'siradaki nesne (aci sirasi)',
    D.YAKLAS: 'ustune git, parmaklar acik\nnesnenin iki yanina in',
    D.DOKUN_OLC: ('gripper kapanir; yalniz GECERLI (iki parmak\ntemasta) ornekler, 0.5 s kayan ortalama,\n'
                  'oturma |dT/dt| < 0.15 C/s (sinirdaysa 2 s)'),
    D.GECERSIZ: 'algilama alaninda nesne yok\n(olcum gecersiz)',
    D.SINIFLANDIR: 'temas kaybi duzeltmesi\n+ esiklerle kademe (0/15/30/50 C)',
    D.TEPKI_TASI: 'soguk -> soguk bolge (1.0x)\nilik -> normal bolge (1.0x)\nsicak -> sicak bolge (1.6x hizli)',
    D.TEPKI_SOGUK_UYARI: 'birak, kol SOLA soguk uyari\npozu, /thermal/warning',
    D.TEPKI_SICAK_UYARI: 'birak, HIZLA geri cekil, kol SAGA\nsicak uyari pozu, /thermal/warning',
    D.HATA: 'nesneyi guvenle birak',
    D.EVE_DON: 'home pozu',
    D.BITTI: 'sonuclar yazildi',
}


def sonraki(durum, olay):
    """Gecis tablosundan sonraki durum; tabloda yoksa ValueError."""
    try:
        return GECISLER[(durum, olay)]
    except KeyError:
        raise ValueError(f'gecersiz gecis: {durum.value} --{olay.value}-->') from None


class OlcumFiltresi:
    """Tek bir dokunusun olcumlerini toplar ve karar verir (her nesnede yeniden olusturulur).

    ekle(t, sicaklik, gecerli): t simulasyon zamani [s]. Gecersiz ornekler sayilir ama karara girmez.
    ortam_c: oda sicakligi (temas kaybi duzeltmesi icin); temas_kaybi: k = tau_temas / tau_ortam
    (0 = duzeltme yok); sinir_bandi_c: esik etrafindaki histerezis/belirsizlik bandi.
    """

    def __init__(self, edges, pencere_s=0.5, oturma_hizi=0.15, oturma_pencere_s=0.5,
                 min_temas_s=1.0, sinir_bandi_c=0.5, min_ornek=5, ortam_c=20.0, temas_kaybi=0.0375,
                 uzun_pencere_s=2.0):
        self.edges = list(edges)
        self.pencere_s = pencere_s
        self.oturma_hizi = oturma_hizi
        self.oturma_pencere_s = oturma_pencere_s
        self.min_temas_s = min_temas_s
        self.min_ornek = min_ornek
        self.ortam_c = float(ortam_c)
        self.temas_kaybi = float(temas_kaybi)
        if not 0.0 <= self.temas_kaybi < 0.5:
            raise ValueError(f'temas_kaybi 0..0.5 olmali: {temas_kaybi}')
        self.sinir_bandi_c = sinir_bandi_c
        self.uzun_pencere_s = uzun_pencere_s
        self.gecerli = []          # (t, C) ham okuma
        self.n_gecersiz = 0
        self.t_ilk_gecerli = None
        self.t_oturma = None       # ilk oturdugu an

    def duzelt(self, okuma):
        """Temas okumasindan nesne sicakligi tahmini (temas kaybi duzeltmesi)."""
        return self.ortam_c + (okuma - self.ortam_c) / (1.0 - self.temas_kaybi)

    def ekle(self, t, sicaklik, gecerli):
        if not gecerli or sicaklik is None or not math.isfinite(sicaklik):
            self.n_gecersiz += 1
            return
        if self.t_ilk_gecerli is None:
            self.t_ilk_gecerli = t
        self.gecerli.append((t, float(sicaklik)))
        if self.t_oturma is None:
            self.oturdu(t)                   # oturduysa t_oturma kaydedilir

    def _pencere(self, t, span):
        return [(ti, v) for ti, v in self.gecerli if t - span <= ti <= t]

    def ortalama(self, t=None, span=None):
        """Son span (varsayilan pencere_s) icindeki gecerli orneklerin ham ortalamasi."""
        if not self.gecerli:
            return None
        t = self.gecerli[-1][0] if t is None else t
        w = self._pencere(t, self.pencere_s if span is None else span)
        return float(np.mean([v for _, v in w])) if w else None

    def tahmin(self, t=None, span=None):
        """Duzeltilmis nesne sicakligi tahmini (kayan ortalamadan)."""
        m = self.ortalama(t, span)
        return None if m is None else self.duzelt(m)

    def std(self, t=None, span=None):
        if not self.gecerli:
            return None
        t = self.gecerli[-1][0] if t is None else t
        w = self._pencere(t, self.pencere_s if span is None else span)
        return float(np.std([v for _, v in w])) if w else None

    def egim(self, t):
        w = self._pencere(t, self.oturma_pencere_s)
        if len(w) < self.min_ornek:
            return None
        ts, vs = np.array(w).T
        if ts[-1] - ts[0] <= 1e-6:
            return None
        return float(np.polyfit(ts - ts[0], vs, 1)[0])

    def oturdu(self, t):
        """Temastan en az min_temas_s gecti ve okuma oturdu mu. Ilk True'da oturma ani (t_oturma)
        kaydedilir (karar dongusu ornekler arasinda da sorabilir; uzatma bu ana gore hesaplanir)."""
        if self.t_ilk_gecerli is None or t - self.t_ilk_gecerli < self.min_temas_s:
            return False
        k = self.egim(t)
        ok = k is not None and abs(k) < self.oturma_hizi
        if ok and self.t_oturma is None:
            self.t_oturma = t
        return ok

    def sinira_yakin(self, deger):
        return any(abs(deger - e) < self.sinir_bandi_c for e in self.edges)

    def uzat_gerekli(self, t):
        """Oturmus tahmin bir sinira sinir_bandi_c'den yakin ve uzun ortalama icin yeterli sure
        henuz gecmedi mi (thermal_pick bu durumda olcume devam eder)."""
        if self.t_oturma is None:
            return False
        m = self.tahmin(t)
        if m is None or not self.sinira_yakin(m):
            return False
        return t - self.t_oturma < self.uzun_pencere_s

    def karar_penceresi(self, t):
        """Karar icin ortalama penceresi [s]: tahmin sinira yakinsa ve yeterli oturmus veri varsa
        uzun pencere, degilse pencere_s."""
        m = self.tahmin(t)
        if (m is not None and self.sinira_yakin(m) and self.t_oturma is not None
                and t - self.t_oturma >= self.pencere_s):
            return min(self.uzun_pencere_s, t - self.t_oturma + self.pencere_s)
        return self.pencere_s

    def karar(self, t):
        """(kademe_indeksi, tahmin_C, sinirda_mi, ham_ortalama_C, pencere_s) ya da gecerli ornek
        yoksa None. Kademe, duzeltilmis ortalamadan classify() ile (oturmadan once de, zaman
        asiminda) bulunur; sinirda: tahmin bir sinira sinir_bandi_c'den yakin."""
        span = self.karar_penceresi(t)
        if len(self._pencere(t, span)) < self.min_ornek:
            return None
        m = self.ortalama(t, span)
        est = self.duzelt(m)
        lv = classify(est, self.edges)
        return lv, est, self.sinira_yakin(est), m, span
