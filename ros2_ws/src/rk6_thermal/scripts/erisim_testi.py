#!/usr/bin/env python3
"""Soru 1 erisim testi: aday nesne yuvalari ve birakma yuvalari dik asagi kavramada IK ile cozuluyor mu.
Cikti rapor/sonuclar/soru1_erisim_testi.txt (bu betigin ciktisi, elle duzenlenmez).
Kullanim (ROS gerekmez, IK yavas, ~10 dk):
  python3 erisim_testi.py > soru1_erisim_testi.txt
Bolum 2'de her yuva ve uc yaw acisi (0, +25, -25 derece) icin ayri sutunlar: kavrama_ok (kavrama
yuksekliginde IK var mi), birakma_ok (5 mm yukarida IK var mi), yaklasma_cm (cozulen en yuksek
yaklasma yuksekligi, cm; '-' = yok).
"""
import math
import os
import sys

import numpy as np

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
for pkg in ('rk6_manipulation', 'rk6_control', 'rk6_thermal'):
    sys.path.insert(0, os.path.join(SRC, pkg))
from rk6_manipulation.ik import fk_tcp, ik_down  # noqa: E402
from rk6_thermal.layout import load_zones, yuvalar  # noqa: E402

ZG = 0.017   # kavrama yuksekligi (manipulator.grasp_h)


def approach(x, y, yaw):
    for h in (0.08, 0.06, 0.045):
        if ik_down(x, y, ZG + h, yaw, n_sym=4)[1]:
            return h
    return None


print('# 1) Izgara: satir = yaricap r [m], sutun = aci [derece] (20 derece adim).')
print('#    Hucre: "." = kavrama yuksekliginde (z = 0.017 m) IK yok; sayi = cozulen en yuksek yaklasma [cm];')
print('#    "-" = kavrama var ama yaklasma yuksekligi yok.')
ACILAR = list(range(-140, 141, 20))
print('aci[derece] ' + ' '.join(f'{a:>5}' for a in ACILAR))
for r in (0.26, 0.30, 0.34):
    row = []
    for a in ACILAR:
        x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        if not ik_down(x, y, ZG, 0.0, n_sym=4)[1]:
            row.append('.')
        else:
            h = approach(x, y, 0.0)
            row.append('-' if h is None else str(int(round(h * 100))))
    print(f'r={r:.2f}      ' + ' '.join(f'{c:>5}' for c in row), flush=True)
print('\n# Uyari pozlari FK (eklem acilari [rad] -> tcp x, y, z [m])')
for ad, q in (('soguk uyari (sol)', [1.0, 0.3, 0.6, 0, 0.7, 0]), ('sicak uyari (sag)', [-1.0, 0.3, 0.6, 0, 0.7, 0])):
    print(f'{ad}: q = {q} -> tcp = {np.round(fk_tcp(np.array(q))[:3, 3], 3).tolist()}')
print('\n# 2) Bolge (z_) ve nesne (y) yuvalari; yaw = kavrama yaw acisi [derece]')
zones = load_zones(os.path.join(SRC, 'rk6_thermal', 'config', 'sicaklik_kademeleri.yaml'))
pts = [(f'z_{k}{i}', x, y) for k, v in zones.items() for i, (x, y) in enumerate(v)]
pts += [(f'y{i}', x, y) for i, (x, y) in enumerate(yuvalar())]
print(f'{"yuva":<10} {"x[m]":>7} {"y[m]":>7} {"r[m]":>6} {"aci[d]":>6} {"yaw[d]":>6} '
      f'{"kavrama_ok":>10} {"birakma_ok":>10} {"yaklasma_cm":>11}')
for name, x, y in pts:
    for yaw_d in (0, 25, -25):
        yaw = math.radians(yaw_d)
        okg = ik_down(x, y, ZG, yaw, n_sym=4)[1]
        okp = ik_down(x, y, ZG + 0.005, yaw, n_sym=4)[1]
        h = approach(x, y, yaw)
        print(f'{name:<10} {x:7.4f} {y:7.4f} {math.hypot(x, y):6.3f} {math.degrees(math.atan2(y, x)):6.0f} '
              f'{yaw_d:6d} {"evet" if okg else "HAYIR":>10} {"evet" if okp else "HAYIR":>10} '
              f'{"-" if h is None else f"{h * 100:.1f}":>11}', flush=True)
