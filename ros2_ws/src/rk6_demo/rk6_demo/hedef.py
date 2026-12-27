"""Haritadan secilen noktaya gitme (demo panelinin "nokta" modu; ROS gerektirmez).

Yol, robotun kendi cikardigi guncel /map uzerinde planlanir (rk6_mapping.planning: kaba izgara, duvardan uzakligi
agirlikli Dijkstra) ve saf takiple izlenir; degerler otomatik kesiftekilerle aynidir (rk6_mapping/config/kesif.yaml).
Yalniz bilinen bos hucrelerden gecilir: henuz gorulmemis bir yere tiklanirsa hedef kabul edilmez.
Guvenlik: onde 0,30 m icinde engel varsa durulur, kisa geri cekilip yeniden planlanir (en cok 3 kez); hedefe 12 s
yaklasilamazsa ya da lazer / odometri 1 s gelmezse hedef birakilir ve robot durur.
"""
import math

import numpy as np

from rk6_mapping import planning as P

PLAN_RES, ROBOT_YARICAP, TEMIZLIK, TEMIZLIK_AGIRLIK = 0.10, 0.22, 0.5, 2.0
W_MAX, ILERI_BAKIS, TOLERANS, DUR_MESAFE = 1.2, 0.45, 0.15, 0.30
YENIDEN_PLAN_S, ILERLEME_S, VERI_S, GERI_S, MAKS_GERI = 2.0, 12.0, 1.0, 1.2, 3
YAKIN_M = 0.4       # tiklanan yer duvara cok yakinsa en cok bu kadar otedeki gecilebilir noktaya kaydirilir


class Ulasilamaz(ValueError):
    """Hedef kabul edilmedi (mesaj sayfada gosterilir)."""


def planla(veri, cozunurluk, origin, poz, hedef):
    """veri: OccupancyGrid [h, w] (satir 0 altta). Donus: yol [(x, y), ...]; olmazsa Ulasilamaz."""
    f = max(int(round(PLAN_RES / cozunurluk)), 1)
    res, (ox, oy) = cozunurluk * f, origin
    durum = P.coarse_grid(veri, f)
    aciklik = P.clearance(durum, res)
    gecilir = P.traversable_mask(durum, aciklik, ROBOT_YARICAP)

    def hucre(x, y):
        return int(math.floor((y - oy) / res)), int(math.floor((x - ox) / res))

    bas = P.nearest_traversable(gecilir, hucre(poz[0], poz[1]), int(0.5 / res))
    if bas is None:
        raise Ulasilamaz('robot duvara cok yakin; once tuslarla biraz uzaklastirin')
    r, c = hucre(*hedef)
    if not (0 <= r < durum.shape[0] and 0 <= c < durum.shape[1]):
        raise Ulasilamaz('nokta haritanin disinda')
    mesafe, ebeveyn = P.dijkstra(gecilir, bas, res, aciklik, TEMIZLIK, TEMIZLIK_AGIRLIK)
    son = P.nearest_traversable(gecilir & np.isfinite(mesafe), (r, c), int(round(YAKIN_M / res)))
    if son is None:
        raise Ulasilamaz({P.UNKNOWN: 'bu nokta henuz haritada yok (gri); once yakinindaki beyaz alana gidin',
                          P.OCC: 'bu nokta duvar ya da engel'}.get(int(durum[r, c]), 'bu noktaya bilinen alandan yol yok'))
    yol = [(ox + (cc + 0.5) * res, oy + (rr + 0.5) * res) for rr, cc in P.extract_path(ebeveyn, son)]
    if son == (r, c):
        yol[-1] = (float(hedef[0]), float(hedef[1]))
    return yol


def aciklik_yonde(tarama, yon=0.0, yari_aci=0.6):
    """tarama: (ranges, angle_min, angle_increment, range_min). Yondeki dar sektorde en yakin engel [m]."""
    menzil, a0, da, alt = tarama
    m = np.asarray(menzil, dtype=np.float64)
    a = a0 + da * np.arange(m.size)
    fark = np.abs((a - yon + np.pi) % (2 * np.pi) - np.pi)
    sec = (fark <= yari_aci) & np.isfinite(m) & (m >= alt)
    return float(m[sec].min()) if sec.any() else math.inf


class HedefSurucu:
    def __init__(self):
        self.yol, self.hedef, self.mesaj, self.durum = [], None, '', 'yok'     # yok | gidiyor | vardi | birakildi

    def ver(self, t, harita, poz, hedef, v_max=0.3):
        """harita: (veri [h, w], cozunurluk, (ox, oy)). Kabul edilmezse Ulasilamaz; eski hedef birakilir."""
        self.birak('')
        self.yol = planla(*harita, poz, hedef)
        self.hedef, self.v_max = self.yol[-1], v_max
        self.t_plan, self.en_iyi, self.t_ilerleme, self.geri_bitis, self.n_geri = t, None, t, None, 0
        self.durum, self.mesaj = 'gidiyor', ''

    def birak(self, neden, durum='birakildi'):
        if self.hedef is not None:
            self.durum, self.mesaj = durum, neden
        self.hedef, self.yol = None, []

    def adim(self, t, harita, poz, tarama, veri_yasi):
        """10 Hz cagrilir. Donus: (v, w); hedef yoksa None. Hedef bu adimda bittiyse (0, 0)."""
        if self.hedef is None:
            return None
        if veri_yasi > VERI_S:
            self.birak('lazer ya da odometri verisi kesildi')
            return 0.0, 0.0
        x, y, yaw = poz
        d = math.hypot(self.hedef[0] - x, self.hedef[1] - y)
        if d < TOLERANS:
            self.birak('', 'vardi')
            return 0.0, 0.0
        if self.geri_bitis is not None:
            if t < self.geri_bitis:
                return (-0.12 if aciklik_yonde(tarama, math.pi, 0.5) > 0.25 else 0.0), 0.0
            self.geri_bitis, self.t_plan = None, -math.inf
        if self.en_iyi is None or d < self.en_iyi - 0.1:
            self.en_iyi, self.t_ilerleme = d, t
        elif t - self.t_ilerleme > ILERLEME_S + 2.0 * len(self.yol) * PLAN_RES / self.v_max:
            self.birak('hedefe yaklasilamadi')      # yol dolambacliysa kus ucusu mesafe gecici olarak artabilir
            return 0.0, 0.0
        if t - self.t_plan > YENIDEN_PLAN_S:
            try:
                self.yol, self.t_plan = planla(*harita, poz, self.hedef), t
            except Ulasilamaz as e:
                self.birak(str(e))
                return 0.0, 0.0
        yakin = min(range(len(self.yol)), key=lambda i: (self.yol[i][0] - x) ** 2 + (self.yol[i][1] - y) ** 2)
        ileri = next((p for p in self.yol[yakin:] if math.hypot(p[0] - x, p[1] - y) >= ILERI_BAKIS), self.yol[-1])
        aci = (math.atan2(ileri[1] - y, ileri[0] - x) - yaw + math.pi) % (2 * math.pi) - math.pi
        if abs(aci) > 0.8:
            return 0.0, math.copysign(min(W_MAX, 1.5 * abs(aci)), aci)
        v = min(self.v_max * (1 - 0.6 * abs(aci) / 0.8), 0.5 * d + 0.08)
        on = aciklik_yonde(tarama)
        if on < DUR_MESAFE:
            self.n_geri += 1
            if self.n_geri > MAKS_GERI:
                self.birak('onde engel var, yol acilamadi')
            else:
                self.geri_bitis = t + GERI_S
            return 0.0, 0.0
        if on < DUR_MESAFE + 0.3:
            v = min(v, 0.1)
        return v, max(-W_MAX, min(W_MAX, 2 * v * math.sin(aci) / ILERI_BAKIS + 0.8 * aci))
