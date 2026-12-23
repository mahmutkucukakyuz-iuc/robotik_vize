#!/usr/bin/env python3
"""Soru 1: esik yakinindaki nesnelerde karar dogrulugu (CEVRIMDISI, ROS'suz Monte Carlo).

Gazebo'suz, ayni kodla bir dokunusu bastan sona benzetir:
  sanal sensorun isil modeli (thermal_model.FingertipSensor, iki parmak, NTC tolerans hatalari
  +0.4 / -0.6 %) -> 10 bit ADC + Gauss gurultusu (0.5 LSB) -> nominal NTC cevirici (ntc.NtcCircuit)
  -> iki parmak ortalamasi (thermal_monitor) -> karar filtresi (state_machine.OlcumFiltresi) ve
  thermal_pick'teki dokunma dongusu (oturma + sinirdaysa 2 s'ye uzatma, en fazla 8 s).
Dokunus senaryosu Gazebo kosularindaki gibi: sensor ortamda (20 C), 2 s parmaklar nesnenin yaninda
(8.5 mm, yakin alan, olcum gecersiz), sonra iki parmak temasta (d = 0).

Karsilastirma icin ESKI karar yontemi de (duzeltmeden onceki surum: histerezis ilk gecerli ornekte,
isil gecis sirasinda baslar; temas kaybi duzeltmesi yok) ayni orneklerle calistirilir.

  ros2 run rk6_thermal soru1_esik_analizi --out <depo>/rapor/sonuclar/soru1_esik_analizi
Cikti: <out>.csv (her sicaklik x yontem: dogru orani), <out>.md, <out>.png (matplotlib varsa).
Bu sonuclar OLCUM DEGIL benzetimdir; Gazebo dogrulamasi: config/yerlesimler/esik_testi.yaml.
"""
import argparse
import csv
import os

import numpy as np

from rk6_thermal.levels import classify, classify_hysteresis
from rk6_thermal.ntc import NtcCircuit
from rk6_thermal.state_machine import OlcumFiltresi
from rk6_thermal.thermal_model import Electrical, FingertipSensor, ThermalParams

EDGES = [0.0, 15.0, 30.0, 50.0]
R0_ERR = {'left': 0.004, 'right': -0.006}


class EskiFiltre:
    """Duzeltmeden ONCEKI karar (karsilastirma icin): kademe ilk gecerli ornekte histerezisle baslar,
    temas kaybi duzeltmesi yok, oturunca 0.5 s ortalama."""

    def __init__(self, edges, hyst=0.5):
        self.f = OlcumFiltresi(edges, temas_kaybi=0.0)
        self.edges, self.hyst, self.kademe = list(edges), hyst, None

    def ekle(self, t, v, ok):
        self.f.ekle(t, v, ok)
        if ok:
            self.kademe = classify_hysteresis(self.f.ortalama(t), self.edges, self.kademe, self.hyst)

    def bitti(self, t):
        return self.f.oturdu(t)

    def karar(self, t):
        m = self.f.ortalama(t)
        return (self.kademe, m) if m is not None else None


def dokunus(obj_c, rng, yontem='yeni', ambient_c=20.0, near_mm=8.5, near_s=2.0, touch_max_s=8.0,
            integrate_hz=100.0, publish_hz=20.0, noise_lsb=0.5):
    """Bir dokunusu benzetir. Doner: (karar kademesi, karar sicakligi [C], olcum suresi [s])."""
    th = ThermalParams()
    sens = {s: FingertipSensor(thermal=th, electrical=Electrical(r0_error=R0_ERR[s], noise_lsb=noise_lsb))
            for s in R0_ERR}
    conv = NtcCircuit()
    flt = OlcumFiltresi(EDGES, ortam_c=ambient_c) if yontem == 'yeni' else EskiFiltre(EDGES)
    dt = 1.0 / integrate_hz
    every = int(round(integrate_hz / publish_hz))
    t, k = 0.0, 0
    t_touch = None
    while True:
        d = near_mm / 1000.0 if t < near_s else 0.0
        for s in sens.values():
            s.step(dt, ambient_c, [(d, obj_c)])
        t += dt
        k += 1
        if k % every:
            continue
        temps = [conv.temp_from_adc(int(s.adc(rng))) for s in sens.values()]
        valid = all(s.contact for s in sens.values())
        flt.ekle(t, float(np.mean(temps)), valid)
        if valid and t_touch is None:
            t_touch = t
        if t_touch is None:
            continue
        el = t - t_touch
        if yontem == 'yeni':
            done = flt.oturdu(t) and not flt.uzat_gerekli(t)
        else:
            done = flt.bitti(t)
        if done or el > touch_max_s:
            break
    dec = flt.karar(t)
    if dec is None:
        return None, None, t - t_touch
    return dec[0], dec[1], t - t_touch


def tarama(offsets, seeds=20, edges=EDGES, yontemler=('eski', 'yeni')):
    rows = []
    for e in edges:
        for off in offsets:
            T = round(e + off, 3)
            gercek = classify(T, EDGES)
            for y in yontemler:
                ok, sure, err = 0, [], []
                for sd in range(seeds):
                    lv, val, el = dokunus(T, np.random.default_rng(1000 * sd + 7), yontem=y)
                    ok += int(lv == gercek)
                    sure.append(el)
                    if val is not None and y == 'yeni':
                        err.append(val - T)
                rows.append({'esik_C': e, 'sapma_C': off, 'nesne_C': T, 'yontem': y, 'n': seeds,
                             'dogru': ok, 'dogru_orani': ok / seeds,
                             'ort_olcum_s': float(np.mean(sure)),
                             'tahmin_hatasi_ort_C': float(np.mean(err)) if err else float('nan'),
                             'tahmin_hatasi_std_C': float(np.std(err)) if err else float('nan')})
    return rows


def main():
    ap = argparse.ArgumentParser(description='Esik yakininda karar dogrulugu (cevrimdisi benzetim)')
    ap.add_argument('--out', default='soru1_esik_analizi')
    ap.add_argument('--seeds', type=int, default=20)
    a = ap.parse_args()
    offsets = [-2.0, -1.0, -0.5, -0.3, -0.2, -0.1, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0]
    rows = tarama(offsets, a.seeds)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)     # ust klasor yoksa olustur
    with open(a.out + '.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    L = ['# Soru 1: esik yakininda karar dogrulugu (cevrimdisi benzetim, OLCUM DEGIL)', '',
         f'Her hucre: {a.seeds} gurultu tohumunda dogru siniflama sayisi. Model ve kod Gazebo kosularindakiyle ayni '
         '(rk6_thermal.esik_analizi). eski = duzeltmeden onceki karar (histerezis isil gecis sirasinda baslar, '
         'temas kaybi duzeltmesi yok); yeni = oturmus + duzeltilmis ortalama, sinirdaysa 2 s ortalama.', '',
         '| Esik [C] | Yontem | ' + ' | '.join(f'{o:+g}' for o in offsets) + ' |',
         '|---|---|' + '---|' * len(offsets)]
    for e in EDGES:
        for y in ('eski', 'yeni'):
            cells = [r for r in rows if r['esik_C'] == e and r['yontem'] == y]
            L.append(f'| {e:g} | {y} | ' + ' | '.join(f"{r['dogru']}/{r['n']}" for r in cells) + ' |')
    yeni = [r for r in rows if r['yontem'] == 'yeni']
    L += ['', 'Sutunlar: nesne sicakligi - esik [C].', '',
          '## Yeni yontemde tahmin hatasi (tahmin - gercek)', '',
          f"- ortalama {np.nanmean([r['tahmin_hatasi_ort_C'] for r in yeni]):+.3f} C, tohumlar arasi standart sapma "
          f"{np.nanmean([r['tahmin_hatasi_std_C'] for r in yeni]):.3f} C (esik basina: "
          + ', '.join(f"{e:g} C: {np.nanmean([r['tahmin_hatasi_ort_C'] for r in yeni if r['esik_C'] == e]):+.3f}"
                      for e in EDGES) + ')',
          f"- ortalama olcum suresi (temastan karara): {np.mean([r['ort_olcum_s'] for r in yeni]):.2f} s "
          f"(sinira 0.5 C'den yakin nesnelerde 2 s'ye uzar)"]
    bad = [r for r in yeni if r['dogru'] < r['n']]
    gen = max((abs(r['sapma_C']) for r in bad), default=0.0)
    L += [f'- yeni yontemde hatali karar goruldugu en buyuk |sapma|: {gen:g} C' if bad else
          '- yeni yontemde taranan tum sapmalarda hatasiz']
    with open(a.out + '.md', 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    print('\n'.join(L))
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(1, 4, figsize=(13, 3.4), sharey=True)
        for ax, e in zip(axs, EDGES):
            for y, st in (('eski', 'o--'), ('yeni', 's-')):
                c = [r for r in rows if r['esik_C'] == e and r['yontem'] == y]
                ax.plot([r['sapma_C'] for r in c], [100 * r['dogru_orani'] for r in c], st, label=y, ms=4)
            ax.axvline(0, color='0.6', lw=0.8)
            ax.set_title(f'esik {e:g} C')
            ax.set_xlabel('nesne - esik [C]')
            ax.grid(alpha=0.3)
        axs[0].set_ylabel('dogru siniflama [%]')
        axs[0].legend()
        fig.suptitle('Esik yakininda karar dogrulugu (cevrimdisi benzetim)', fontsize=11)
        fig.tight_layout()
        fig.savefig(a.out + '.png', dpi=140)
        print('PNG:', a.out + '.png')
    except ImportError:
        print('matplotlib yok: PNG uretilmedi')


if __name__ == '__main__':
    main()
