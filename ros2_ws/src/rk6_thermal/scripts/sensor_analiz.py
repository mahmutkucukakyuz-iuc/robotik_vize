#!/usr/bin/env python3
"""Soru 1 sensor karsilastirmasi: sensor_kayit.py ciktisini analiz eder.
Kullanim: python3 sensor_analiz.py kayit.json karsilastirma.md"""
import json, sys, bisect
import numpy as np
rows = json.load(open(sys.argv[1]))
out = sys.argv[2]
ser = {}
for t, pre, s, k, v in rows:
    ser.setdefault((pre, s, k), []).append((t, v))
L = ['# Soru 1: sanal sensor dugumu ile Gazebo C++ eklentisinin karsilastirmasi', '',
     'Ayni simulasyonda (yerlesim_1, sensor_source:=gazebo, survey_only:=true) Gazebo eklentisi `/gripper_tip/*`,',
     'sanal sensor dugumu ayni anda `/gripper_tip_node/*` konularina yayinladi. Ornekler simulasyon zamaninda en yakin',
     'zamanla eslestirildi (en fazla 30 ms fark).', '',
     '| Taraf | Buyukluk | Eslesen ornek | Ortalama mutlak fark | %95 mutlak fark | En buyuk mutlak fark |', '|---|---|---|---|---|---|']
for s in ('left', 'right'):
    for k, unit in (('ideal_temperature', 'C'), ('distance', 'mm'), ('contact', '-'), ('adc', 'LSB')):
        a = ser.get(('/gripper_tip', s, k), []); b = ser.get(('/gripper_tip_node', s, k), [])
        if not a or not b:
            L.append(f'| {s} | {k} | 0 | - | - | - |'); continue
        bt = [x[0] for x in b]
        d = []
        for t, v in a:
            i = bisect.bisect_left(bt, t)
            best = min((j for j in (i - 1, i) if 0 <= j < len(b)), key=lambda j: abs(bt[j] - t))
            if abs(bt[best] - t) <= 0.03:
                if k == 'distance' and (v < 0 or b[best][1] < 0 or v > 0.05):
                    continue          # uzak (50 mm ustu) mesafeler ilgisiz
                d.append(abs(v - b[best][1]) * (1000 if k == 'distance' else 1))
        d = np.array(d)
        L.append(f'| {s} | {k} [{unit}] | {len(d)} | {d.mean():.3f} | {np.percentile(d, 95):.3f} | {d.max():.3f} |')
L += ['', 'Not: mesafe yalniz 50 mm altindaki ornekler icin karsilastirildi. Eklenti 1 ms fizik adiminda, dugum 100 Hz',
      've TF (joint_states, ~gecikmeli) ile calistigi icin hareket sirasinda kucuk farklar beklenir.']
open(out, 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
