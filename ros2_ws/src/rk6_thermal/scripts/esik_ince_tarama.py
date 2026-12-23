#!/usr/bin/env python3
"""Soru 1: kalan belirsiz bandi bulmak icin esige cok yakin (+-0.01..0.1 C) ince tarama
(CEVRIMDISI benzetim, OLCUM DEGIL; rk6_thermal.esik_analizi ile ayni model ve karar kodu).

  python3 esik_ince_tarama.py --out <depo>/rapor/sonuclar/soru1_esik_ince_tarama [--seeds 40]
"""
import argparse
import csv
import os

from rk6_thermal.esik_analizi import EDGES, tarama


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='soru1_esik_ince_tarama')
    ap.add_argument('--seeds', type=int, default=40)
    a = ap.parse_args()
    offsets = [-0.1, -0.05, -0.03, -0.02, -0.01, 0.01, 0.02, 0.03, 0.05, 0.1]
    rows = tarama(offsets, a.seeds, yontemler=('yeni',))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)     # ust klasor yoksa olustur
    with open(a.out + '.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    L = ['# Soru 1: esige cok yakin nesnelerde karar (ince tarama, cevrimdisi benzetim, OLCUM DEGIL)', '',
         f'Yeni karar yontemi; her hucre {a.seeds} gurultu tohumunda dogru siniflama sayisi. '
         'Sutunlar: nesne sicakligi - esik [C].', '',
         '| Esik [C] | ' + ' | '.join(f'{o:+g}' for o in offsets) + ' |', '|---|' + '---|' * len(offsets)]
    for e in EDGES:
        cells = [r for r in rows if r['esik_C'] == e]
        L.append(f'| {e:g} | ' + ' | '.join(f"{r['dogru']}/{r['n']}" for r in cells) + ' |')
    bad = [r for r in rows if r['dogru'] < r['n']]
    L += ['', ('Hatali karar goruldugu en buyuk |sapma|: '
               f"{max(abs(r['sapma_C']) for r in bad):g} C" if bad else 'Taranan tum sapmalarda hatasiz.')]
    with open(a.out + '.md', 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
