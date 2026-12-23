#!/usr/bin/env python3
"""Final raporunun ham kayittan uretilen iki sekli (WSL'de calisir, simulasyon baslatmaz).

  python3 sekil_uret.py --raw ~/rk6_video_raw_soru1_v4

Kaynak: Soru 1 video kaydi (yerlesim 1, tohum 7, kod ozeti 97877287541c): log.jsonl ve overview/ kareleri.
Uretilen: sekiller/soru1_tepkiler.jpg (dort tepki), sekiller/soru1_sicaklik_izi.png (/gripper_temperature izi).
"""
import argparse
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

RENK = {'cok_soguk': '#1d4ed8', 'soguk': '#0ea5e9', 'ilik': '#16a34a', 'sicak': '#ea580c', 'cok_sicak': '#dc2626'}
AD = {'cok_soguk': 'çok soğuk', 'soguk': 'soğuk', 'ilik': 'ılık', 'sicak': 'sıcak', 'cok_sicak': 'çok sıcak'}
KUP = {'icecek': 'içecek', 'corba': 'çorba'}


def tr(x, n=1):
    return f'{x:.{n}f}'.replace('.', ',').replace('-', '−')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', default='~/rk6_video_raw_soru1_v4')
    a = ap.parse_args()
    raw = os.path.expanduser(a.raw)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sekiller')
    os.makedirs(out, exist_ok=True)
    kayit = [json.loads(s) for s in open(os.path.join(raw, 'log.jsonl'), encoding='utf-8')]
    olay = [d for d in kayit if d.get('kind') == 'event']
    karar = [d for d in olay if d['type'] == 'decision']
    kareler = sorted(os.listdir(os.path.join(raw, 'overview')))
    kt = [int(k.split('.')[0]) * 1e-9 for k in kareler]

    def kare(t):
        i = min(range(len(kt)), key=lambda j: abs(kt[j] - t))
        return Image.open(os.path.join(raw, 'overview', kareler[i])).convert('RGB')

    def an(tur, obj, dt):
        return next(d['t'] for d in olay if d['type'] == tur and d.get('obj') == obj) + dt

    # uyari mesaji kol daha kupun ustundeyken yayinlanir; uyari pozu tepkinin 11. (soguk) ve 7. (sicak) saniyesinde
    panel = [('buz', 'reject', 11.0, 'a) Çok soğuk (−18 °C): bırakır, soğuk uyarı pozu'),
             ('icecek', 'released', -0.6, 'b) Soğuk (8 °C): soğuk bölgesine taşır'),
             ('su', 'released', -0.6, 'c) Ilık (20 °C): normal bölgeye taşır'),
             ('ocak', 'reject', 7.0, 'd) Çok sıcak (85 °C): bırakır, sıcak uyarı pozu')]
    ims = [kare(an(tur, obj, dt)) for obj, tur, dt, _ in panel]
    w, h = 900, round(900 * ims[0].height / ims[0].width)
    font = ImageFont.truetype(os.path.join(matplotlib.get_data_path(), 'fonts', 'ttf', 'DejaVuSans.ttf'), 27)
    tuval = Image.new('RGB', (2 * w + 20, 2 * (h + 50) + 10), 'white')
    d = ImageDraw.Draw(tuval)
    for i, (im, p) in enumerate(zip(ims, panel)):
        x, y = (i % 2) * (w + 20), (i // 2) * (h + 60)
        tuval.paste(im.resize((w, h), Image.LANCZOS), (x, y))
        d.text((x + 4, y + h + 8), p[3], font=font, fill='#1b1f24')
    tuval.save(os.path.join(out, 'soru1_tepkiler.jpg'), quality=90)

    T = [(d['t'], d['value'], d['var'] >= 0) for d in kayit if d.get('kind') == 'temp']
    t, v = [x[0] for x in T], [x[1] for x in T]
    fig, ax = plt.subplots(figsize=(10, 3.9), dpi=170)
    bas = None
    for i, x in enumerate(T):
        if x[2] and bas is None:
            bas = x[0]
        if bas is not None and (not x[2] or i == len(T) - 1):
            ax.axvspan(bas, x[0], color='#d7ead9', lw=0)
            bas = None
    for e in (0, 15, 30, 50):
        ax.axhline(e, color='#9aa3ad', lw=0.8, ls='--')
    ax.plot(t, v, color='#1b1f24', lw=1.1)
    for k in karar:
        r = RENK[k['level']]
        ax.plot([k['t']], [k['temp']], 'o', color=r, ms=6, zorder=5)
        alt = k['temp'] < 10
        ax.annotate(f"{KUP.get(k['obj'], k['obj'])}\n{tr(k['temp'])} °C\n{AD[k['level']]}", (k['t'], k['temp']),
                    textcoords='offset points', xytext=(0, -9 if alt else 9), ha='center', va='top' if alt else 'bottom',
                    fontsize=8, color=r, zorder=6,
                    bbox={'fc': 'white', 'ec': 'none', 'alpha': 0.75, 'pad': 0.6})
    ax.set_ylim(-48, 118)
    ax.set_xlim(0, t[-1])
    ax.set_yticks([-20, 0, 15, 30, 50, 85])
    ax.set_xlabel('simülasyon zamanı [s]')
    ax.set_ylabel('/gripper_temperature [°C]')
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'soru1_sicaklik_izi.png'))
    print('yazildi:', out, '| kararlar:', [(k['obj'], round(k['temp'], 2), k['level']) for k in karar])


if __name__ == '__main__':
    main()
