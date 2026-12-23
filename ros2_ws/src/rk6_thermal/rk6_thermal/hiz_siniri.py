#!/usr/bin/env python3
"""Eklem hiz siniri payi: gonderilen yorungenin surelerini, konum komutunun tepe eklem hizina gore
uzatir. Ayrica yorunge sonucu icin zaman asimini ve basarisiz hareketten sonraki tazelemeyi tasir.
Bu dosya ROS gerektirmez (birim testi: test/test_hiz_siniri.py).

Neden gerekli (olcum 2026-12-14, iki simulasyon ayni anda kosarken):
  ros2_control eklem limitleyicisi konum komutunun bir kontrol adimindaki degisimini
  hiz siniri x NOMINAL periyot ile sinirlar (kol: 2.0 rad/s x 0.01 s = 0.02 rad). gz_ros2_control'de
  iki kontrolcu guncellemesi arasindaki simulasyon suresi ise her zaman 10 ms degildir: makine
  yukluyken gorev sirasinda 15..19 ms'lik araliklar olculdu (tek simulasyonda en cok 13 ms).
  JTC komutu zamana gore ornekledigi icin
      komut adimi = komut hizi x gercek aralik
  olur; hiz sinirinin ALTINDAKI 1.5 rad/s'lik komut hizi 15 ms'lik aralikta 0.0225 rad'lik adim
  verir ve "Command of at least one joint is out of limits" hatasi yazilir (komut kirpilir).
Cozum: komutun tepe hizi dusuk tutulur. Tepe hiz v iken limit ancak aralik > 0.02 / v oldugunda
asilir: 0.8 rad/s -> 25 ms, 1.0 rad/s -> 20 ms (bkz. tolere_aralik_s).

Zaman asimi (olcum 2026-12-14, video kaydi): rk6_control TrajectoryClient yorunge sonucunu
"sure + 15 s" DUVAR saatiyle bekler; sure ise simulasyon zamanidir. Kameralar acikken simulasyon /
duvar saati orani 0.22'ye dustu, 5.6 s'lik uyari pozu hareketi 25 s surdu ve 20.6 s'de iptal edildi.
Cozum: zaman asimini bu dosya verir, simulasyon hizindan bagimsiz bir taban orana gore
(bkz. duvar_zaman_asimi).

Bayat eklem durumu: basarisiz bir hareketten sonra (zaman asimi, iptal, hata kodu) hareket kodu
"planlanan son eklem durumu"nu guncellemez; sonraki yorunge o eski degerden planlanirsa sure
uzatilmaz ve komut sicrar. Sarmalayici basarisiz her hareketten sonra `basarisiz` geri cagrisini
calistirir; cagiran orada eklem durumunu gercek konumdan tazeler (bkz. DurmaIzleyici).
"""

# Tek noktali JTC yorungesi (basta ve sonda hiz 0, kubik gecis): tepe hiz = 1.5 x ortalama hiz
KUBIK_TEPE_ORANI = 1.5


def komut_tepe_hizi(q0, noktalar, sureler):
    """JTC'nin uretecegi konum komutunun tepe eklem hizi [rad/s].

    q0: yorungenin basladigi eklem konumlari; noktalar[k]: hedef konumlar; sureler[k]: baslangictan
    gecen sure [s] (artan). rk6_control.common.TrajectoryClient'in gonderdigi yorungeye gore:
      tek nokta -> son noktada hiz 0 verilir, JTC kubik gecer: tepe = 1.5 x ortalama hiz
      cok nokta -> ara noktalarda hiz verilmez, JTC noktalar arasinda dogrusal gider:
                   tepe = parca ortalama hizlarinin en buyugu
    (iki kural da kayitli komuttan dogrulandi: 3.004 rad / 3.004 s -> 1.500 rad/s; alti noktali
    0.467 rad / 1.0 s dogrusal hareket -> 0.702 rad/s).
    """
    if not noktalar or len(noktalar) != len(sureler):
        raise ValueError('noktalar ve sureler bos olmamali ve ayni uzunlukta olmali')
    oran = KUBIK_TEPE_ORANI if len(noktalar) == 1 else 1.0
    tepe, onceki, t_onceki = 0.0, q0, 0.0
    for q, t in zip(noktalar, sureler):
        dt = float(t) - t_onceki
        if dt <= 0.0:
            raise ValueError('sureler pozitif ve artan olmali')
        yol = max(abs(float(a) - float(b)) for a, b in zip(q, onceki))
        tepe = max(tepe, oran * yol / dt)
        onceki, t_onceki = q, float(t)
    return tepe


def sinirli_sureler(q0, noktalar, sureler, tepe_siniri):
    """Komut tepe hizi tepe_siniri'ni [rad/s] asmayacak sekilde butun sureleri ayni oranda uzatir.

    (yeni sureler, olcek) dondurur; olcek >= 1 (1 = degismedi). Yol ve noktalar degismez, hareket
    yalniz yavaslar; zaten yavas olan hareket hizlandirilmaz.
    """
    if tepe_siniri <= 0.0:
        raise ValueError('tepe_siniri pozitif olmali')
    olcek = max(1.0, komut_tepe_hizi(q0, noktalar, sureler) / tepe_siniri)
    return [float(t) * olcek for t in sureler], olcek


def tolere_aralik_s(tepe_hizi, hiz_siniri=2.0, periyot_s=0.01):
    """Komut tepe hizi tepe_hizi iken limitleyicinin tetiklenmedigi en uzun guncelleme araligi [s]
    (limit: adim <= hiz_siniri x periyot_s; adim = tepe_hizi x aralik)."""
    return hiz_siniri * periyot_s / tepe_hizi


def duvar_zaman_asimi(sure_s, taban_oran=0.1, pay_s=15.0):
    """Yorunge sonucunun DUVAR saatiyle beklenecegi en uzun sure [s]: sure_s / taban_oran + pay_s.

    sure_s simulasyon zamanidir; simulasyon / duvar saati orani taban_oran'dan dusuk olmadikca
    hareket zaman asimina dusmez. taban_oran olculen hiza gore AYARLANMAZ: makineye ve acik
    kameralara gore degisen oranin altinda kalan muhafazakar bir tabandir (0 < taban_oran <= 1).
    """
    if not 0.0 < taban_oran <= 1.0:
        raise ValueError('taban_oran 0 ile 1 arasinda olmali (0 haric)')
    if pay_s < 0.0 or sure_s < 0.0:
        raise ValueError('sure_s ve pay_s negatif olamaz')
    return float(sure_s) / taban_oran + pay_s


def dayanilan_oran(sure_s, taban_oran=0.1, pay_s=15.0):
    """sure_s'lik hareketin zaman asimina dusmeden bittigi en dusuk simulasyon / duvar saati orani
    (sabit pay sayesinde taban_oran'dan kucuktur; uzun harekette taban_oran'a yaklasir)."""
    return float(sure_s) / duvar_zaman_asimi(sure_s, taban_oran, pay_s)


class DurmaIzleyici:
    """Kol durdu mu: art arda ornek_sayisi ornekte butun eklem hizlari hiz_esigi'nin altinda.

    Iptal edilen yorungeden sonra eklem durumu ancak kol durunca okunur. t_baslangic verilmisse
    ondan eski damgali ornekler (iptalden once yola cikmis mesajlar) sayilmaz.
    """

    def __init__(self, hiz_esigi, ornek_sayisi, t_baslangic=None):
        if hiz_esigi <= 0.0 or ornek_sayisi < 1:
            raise ValueError('hiz_esigi pozitif, ornek_sayisi en az 1 olmali')
        self.hiz_esigi = float(hiz_esigi)
        self.ornek_sayisi = int(ornek_sayisi)
        self.t_baslangic = t_baslangic
        self.sakin = 0              # art arda sakin ornek sayisi
        self.ornek = 0              # sayilan toplam ornek
        self.son_hiz = None         # son ornekteki en buyuk |eklem hizi|

    def ekle(self, t, hizlar):
        """Bir /joint_states ornegi (damga t [s], eklem hizlari). Durduysa True dondurur."""
        if self.t_baslangic is not None and t < self.t_baslangic:
            return self.durdu
        self.ornek += 1
        self.son_hiz = max(abs(float(v)) for v in hizlar)
        self.sakin = self.sakin + 1 if self.son_hiz < self.hiz_esigi else 0
        return self.durdu

    @property
    def durdu(self):
        return self.sakin >= self.ornek_sayisi


class ZamanAsimliIstemci:
    """Yorunge istemcisini (rk6_control.common.TrajectoryClient) sarar: cagiran zaman asimi
    vermediyse `zaman_asimi(sure_s)` ile verir, basarisiz hareketten sonra `basarisiz(mesaj)`
    geri cagrisini calistirir, gerisini aynen iletir (gripper istemcisi boyle sarilir).

    zaman_asimi: yorunge suresinden [s, simulasyon] duvar saati zaman asimini [s] veren fonksiyon
    (None: istemcinin kendi kurali, "sure + 15 s"). basarisiz: None ya da tek argumanli fonksiyon.
    """

    def __init__(self, istemci, zaman_asimi=None, basarisiz=None):
        self._istemci = istemci
        self._zaman_asimi = zaman_asimi
        self._basarisiz = basarisiz
        self.son_basarili = True    # son yorunge basariyla bitti mi
        self.son_zaman_asimi = None     # son yorungeye verilen zaman asimi [s] (izleme / test)
        self.en_uzun_sure = 0.0     # gonderilen en uzun yorunge suresi [s] (izleme)

    def wait_for_server(self, timeout_s=30.0):
        return self._istemci.wait_for_server(timeout_s)

    def move(self, positions, duration_s, timeout_s=None):
        return self.move_path([positions], [duration_s], timeout_s)

    def move_path(self, points, times, timeout_s=None):
        return self._gonder(points, times, timeout_s)

    def _gonder(self, points, times, timeout_s):
        sure = float(times[-1])
        if timeout_s is None and self._zaman_asimi is not None:
            timeout_s = self._zaman_asimi(sure)
        self.son_zaman_asimi = timeout_s
        self.en_uzun_sure = max(self.en_uzun_sure, sure)
        ok, msg = self._istemci.move_path(points, times, timeout_s)
        self.son_basarili = bool(ok)
        if not ok and self._basarisiz is not None:
            self._basarisiz(msg)
        return ok, msg


class HizSinirliKol(ZamanAsimliIstemci):
    """Kol yorunge istemcisini (rk6_control.common.TrajectoryClient) sarar: gonderilen her
    yorungenin surelerini komut tepe hizi sinirina gore uzatir, gerisini aynen iletir.

    rk6_manipulation'daki hareket kodu (goto, linear, go_home ...) degismez; ayni noktalarla ayni
    move / move_path arayuzunu cagirir. baslangic(): yorungenin baslayacagi eklem konumlari (ya da
    None: henuz bilinmiyor, sure degistirilmez). tepe_siniri(): o an gecerli sinir [rad/s].
    zaman_asimi ve basarisiz: bkz. ZamanAsimliIstemci. Zaman asimi UZATILMIS sureden hesaplanir;
    basarisiz geri cagrisi donmeden once baslangic()'in dondurdugu durum tazelenmis olmalidir ki
    sonraki yorunge gercek konumdan uzatilsin.
    """

    def __init__(self, istemci, baslangic, tepe_siniri, zaman_asimi=None, basarisiz=None):
        super().__init__(istemci, zaman_asimi, basarisiz)
        self._baslangic = baslangic
        self._tepe_siniri = tepe_siniri
        self.son_olcek = 1.0        # son yorungede surelerin carpildigi oran (izleme / test)

    def move_path(self, points, times, timeout_s=None):
        q0 = self._baslangic()
        self.son_olcek = 1.0
        if q0 is not None:
            times, self.son_olcek = sinirli_sureler(q0, points, times, self._tepe_siniri())
        return self._gonder(points, times, timeout_s)
