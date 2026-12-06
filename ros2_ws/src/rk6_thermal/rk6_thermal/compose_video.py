#!/usr/bin/env python3
"""compose_video: demo_recorder'in ham kaydini (~/rk6_video_raw) 1920x1080, 30 fps video
karelerine cevirir (~/rk6_video/frames/%06d.jpg). Kodlama (H.264) ffmpeg ile ayrica yapilir.

Kurgu (A acilisi, okuma zinciri surumu; KURGU-NOTU.md):
  1. Acilis (gercek hiz, ~4 s): parmaklar 85 C'lik kupe degiyor, panel "ADC -> C"; robot birakir.
     Yazi: "Sağ parmak <ADC> okudu." / "Bu, <T, 1 ondalik> °C demek." Tablo yalniz bu kupu gosterir,
     ust seritte ortalama sicaklik yazmaz (acilista tek sayi).
  2. Aciklama (~28,5 s): devre semasi (5 V - 10 kOhm - NTC - ADC) ve kayittaki gercek sayilarla
     6 adim (4,5 s, son adim 6 s): isi -> direnc -> gerilim -> ADC sayisi -> direnc -> Beta -> C -> kademe.
  3. Tam tur (2x hiz): 6 kup; panelde canli ADC ve cevrilen sicaklik.
  4. Sonuc karti (12 s).

Kullanim: ros2 run rk6_thermal compose_video [--raw ~/rk6_video_raw] [--out ~/rk6_video]
"""
import argparse
import bisect
import glob
import json
import os
import shutil

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from rk6_thermal.levels import classify

W, H, FPS = 1920, 1080, 30
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

NAMES = {'buz': 'Buz', 'icecek': 'Soğuk içecek', 'oda': 'Oda sıcaklığında',
         'sinir': 'Sınırdaki küp', 'kahve': 'Sıcak kahve', 'ocak': 'Ocaktan yeni'}
TRUE_C = {'buz': -18.0, 'icecek': 6.0, 'oda': 24.0, 'sinir': 31.0, 'kahve': 42.0, 'ocak': 85.0}
LEVELS = ['cok_soguk', 'soguk', 'ilik', 'sicak', 'cok_sicak']
LEVEL_TR = ['ÇOK SOĞUK', 'SOĞUK', 'ILIK', 'SICAK', 'ÇOK SICAK']
LEVEL_RGB = [(120, 200, 255), (40, 120, 235), (110, 190, 110), (255, 150, 40), (235, 45, 35)]
ZONE_TR = {'soguk': 'soğuk', 'normal': 'normal', 'sicak': 'sıcak'}
BG = (17, 19, 24)
PANEL = (28, 31, 38)
TXT = (235, 237, 240)
DIM = (150, 155, 165)


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


F = {k: font(*v) for k, v in {
    'cap': (34, True), 'small': (20, False), 'small_b': (20, True), 'tab': (24, False),
    'tab_b': (24, True), 'big': (112, True), 'lvl': (46, True), 'hook': (66, True),
    'title': (54, True), 'mid': (30, False), 'mid_b': (30, True), 'tag': (28, True),
    'hook2': (54, True)}.items()}


def load(raw):
    over = sorted(glob.glob(os.path.join(raw, 'overview', '*.jpg')))
    wrist = sorted(glob.glob(os.path.join(raw, 'wrist', '*.jpg')))
    o_t = [int(os.path.basename(p)[:-4]) * 1e-9 for p in over]
    w_t = [int(os.path.basename(p)[:-4]) * 1e-9 for p in wrist]
    temps, events, tips, chain = [], [], [], []
    with open(os.path.join(raw, 'log.jsonl'), encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            {'temp': temps, 'tip': tips, 'chain': chain}.get(r['kind'], events).append(r)
    for lst in (temps, events, tips, chain):
        lst.sort(key=lambda r: r['t'])
    return over, o_t, wrist, w_t, temps, events, tips, chain


class Timeline:
    def __init__(self, temps, events, tips=(), chain=()):
        self.chain = {}
        for r in chain:
            self.chain.setdefault((r['side'], r['key']), ([], []))
            ts, vs = self.chain[(r['side'], r['key'])]
            ts.append(r['t'])
            vs.append(r['v'])
        self.tips = list(tips)
        self.pt = [r['t'] for r in self.tips]
        self.tt = [r['t'] for r in temps]
        self.tv = [r['value'] for r in temps]
        self.events = events
        self.et = [e['t'] for e in events]
        start = next((e for e in events if e['type'] == 'start'), {})
        self.edges = start.get('edges', [0.0, 15.0, 30.0, 50.0])
        self.objs = []
        for e in events:
            if 'obj' in e and e['obj'] not in self.objs:
                self.objs.append(e['obj'])

    def temp(self, t):
        i = bisect.bisect_right(self.tt, t) - 1
        return None if i < 0 else self.tv[i]

    def chain_at(self, side, key, t):
        ts, vs = self.chain.get((side, key), ([], []))
        i = bisect.bisect_right(ts, t) - 1
        return None if i < 0 else vs[i]

    def tip(self, t):
        i = bisect.bisect_right(self.pt, t) - 1
        return None if i < 0 else self.tips[i]

    def history(self, t, span):
        i0 = bisect.bisect_left(self.tt, t - span)
        i1 = bisect.bisect_right(self.tt, t)
        return self.tt[i0:i1], self.tv[i0:i1]

    def upto(self, t):
        return self.events[:bisect.bisect_right(self.et, t)]

    def caption(self, t):
        evs = self.upto(t)
        if not evs:
            return 'Hazırlanıyor'
        e = evs[-1]
        n = NAMES.get(e.get('obj'), e.get('obj', ''))
        dec = next((d for d in reversed(evs) if d['type'] == 'decision' and d.get('obj') == e.get('obj')), None)
        k = e['type']
        if k == 'start':
            return 'Görev: 6 küp. Robot her küpe insan eli gibi dokunarak sıcaklığını hissediyor'
        if k == 'approach':
            # parmak uzakta nesneyi hissetmez; panelde onceki kupten kalan isi oda sicakligina doner
            return f'{n}: üstüne gidiliyor (uzakta; parmak önceki küpten oda sıcaklığına dönüyor)'
        if k == 'near':
            return f'{n}: parmaklar küpün iki yanında, dokunmadan'
        if k == 'touch':
            return f'{n}: dokunuyor, sıcaklığı hissediyor'
        if k in ('decision', 'reject') and dec:
            head = f'{n}: {dec["temp"]:.1f}'.replace('.', ',') + f' °C → {LEVEL_TR[dec["level_i"]]} → '
            if dec['action'] == 'reddet':
                return head + 'bırakıyor, elini çekiyor'
            return head + f'{ZONE_TR.get(dec["zone"], dec["zone"])} bölgesine taşınacak'
        if k == 'grasp':
            return f'{n}: kavranıyor'
        if k == 'carry':
            z = ZONE_TR.get(e.get('zone'), e.get('zone'))
            fast = ' (hızlı: sıcak nesne gripper\'da kısa kalsın)' if e.get('speed', 1) > 1 else ''
            return f'{n}: {z} bölgesine taşınıyor{fast}'
        if k == 'released':
            return f'{n}: {ZONE_TR.get(e.get("zone"), e.get("zone"))} bölgesine bırakıldı'
        if k in ('home', 'end'):
            return 'Görev bitti: kol başlangıç konumuna dönüyor'
        return ''

    def rows(self, t):
        evs = self.upto(t)
        out = []
        for o in self.objs:
            r = {'obj': o, 'temp': None, 'near': None, 'lv': None, 'res': '—', 'active': False}
            for e in evs:
                if e.get('obj') != o:
                    continue
                r['active'] = True
                if e['type'] == 'decision':
                    r.update(temp=e['temp'], near=e.get('near'), lv=e['level_i'],
                             res='reddedildi' if e['action'] == 'reddet' else 'taşınıyor')
                elif e['type'] == 'released':
                    r['res'] = f'{ZONE_TR.get(e.get("zone"), e.get("zone"))} bölgesine bırakıldı'
            out.append(r)
        cur = evs[-1].get('obj') if evs and evs[-1]['type'] not in ('home', 'end') else None
        for r in out:
            r['current'] = r['obj'] == cur
        return out


def paste(canvas, img_bgr, x, y, w, h):
    img = cv2.resize(img_bgr, (w, h), interpolation=cv2.INTER_AREA)
    canvas.paste(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)), (x, y))


def chip(d, x, y, text, rgb, f):
    tw = d.textlength(text, font=f)
    d.rounded_rectangle([x, y, x + tw + 20, y + f.size + 12], radius=8, fill=rgb)
    d.text((x + 10, y + 5), text, font=f, fill=(15, 15, 15))
    return tw + 20


def tip_panel(d, x0, y0, w, h, tl, t):
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=PANEL)
    d.text((x0 + 24, y0 + 16), 'Parmak ucu sıcaklık sensörü (temaslı, iki parmak)', font=F['small_b'], fill=DIM)
    temp = tl.temp(t)
    if temp is None:
        d.text((x0 + 24, y0 + 70), 'bekleniyor', font=F['lvl'], fill=DIM)
        return
    lv = classify(temp, tl.edges)
    tip = tl.tip(t)
    touching = bool(tip and tip['contact'])
    # karar yalniz temasla verilir: temas yokken kademe adi yerine 'temas yok'
    col = LEVEL_RGB[lv] if touching else TXT
    d.text((x0 + 24, y0 + 48), f'{temp:5.1f} °C'.replace('.', ','), font=F['big'], fill=col)
    d.text((x0 + 28, y0 + 178), LEVEL_TR[lv] if touching else 'temas yok', font=F['lvl'],
           fill=col if touching else DIM)
    if tip is not None:
        if tip['contact']:
            chip(d, x0 + 400, y0 + 186, 'TEMAS', (120, 220, 140), F['tag'])
        else:
            ds = [v for v in (tip['dl'], tip['dr']) if v is not None and v >= 0]
            dmin = min(ds) * 1000 if ds else None
            lab = 'uzakta: > 20 mm' if dmin is None or dmin >= 20 else f'mesafe {dmin:.1f} mm'.replace('.', ',')
            d.text((x0 + 400, y0 + 192), lab, font=F['tab_b'], fill=DIM)
    # kademe cubugu: -30..100 C
    bx0, bx1, by = x0 + 30, x0 + w - 30, y0 + 270
    lo, hi = -30.0, 100.0

    def px(v):
        return bx0 + (min(max(v, lo), hi) - lo) / (hi - lo) * (bx1 - bx0)
    bounds = [lo] + list(tl.edges) + [hi]
    for i in range(5):
        d.rectangle([px(bounds[i]), by, px(bounds[i + 1]), by + 26], fill=LEVEL_RGB[i])
    for e in tl.edges:
        d.line([px(e), by - 6, px(e), by + 32], fill=TXT, width=2)
        lab = f'{e:g}'
        d.text((px(e) - d.textlength(lab, font=F['small']) / 2, by + 36), lab, font=F['small'], fill=DIM)
    m = px(temp)
    d.polygon([(m, by - 2), (m - 12, by - 22), (m + 12, by - 22)], fill=TXT)
    # okuma zinciri: ham ADC -> cevrilen sicaklik (her parmak)
    al, ar = tl.chain_at('left', 'adc', t), tl.chain_at('right', 'adc', t)
    cl, cr = tl.chain_at('left', 'temperature', t), tl.chain_at('right', 'temperature', t)
    if None not in (al, ar, cl, cr):
        txt = f'ADC  sol {al:.0f} · sağ {ar:.0f}   →   {cl:.1f} / {cr:.1f} °C'.replace('.', ',')
        d.text((x0 + 30, y0 + 346), txt, font=F['tab_b'], fill=TXT)
    # son 15 s grafik
    gx0, gy0, gx1, gy1 = x0 + 30, y0 + 390, x0 + w - 30, y0 + h - 24
    d.rectangle([gx0, gy0, gx1, gy1], outline=(60, 64, 72))
    d.text((gx0 + 8, gy0 + 6), 'son 15 s', font=F['small'], fill=DIM)
    ts, vs = tl.history(t, 15.0)
    if len(ts) > 1:
        pts = [(gx0 + (tt - (t - 15.0)) / 15.0 * (gx1 - gx0),
                gy1 - (min(max(v, lo), hi) - lo) / (hi - lo) * (gy1 - gy0)) for tt, v in zip(ts, vs)]
        d.line(pts, fill=col, width=3)


def table(d, x0, y0, w, h, tl, t, only=None):
    """only: yalniz bu nesnenin satiri (acilista tablo sonucu onceden gostermesin)."""
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=PANEL)
    cols = [x0 + 24, x0 + 300, x0 + 470, x0 + 650, x0 + 860]
    for c, lab in zip(cols, ['Küp', 'Yanında', 'Dokununca', 'Kademe', 'Tepki']):
        d.text((c, y0 + 12), lab, font=F['small_b'], fill=DIM)
    rh = (h - 46) / 6
    rows = [r for r in tl.rows(t) if only is None or r['obj'] == only]
    for k, r in enumerate(rows):
        y = y0 + 44 + k * rh
        if r['current']:
            d.rectangle([x0 + 6, y, x0 + w - 6, y + rh - 4], fill=(48, 53, 64))
        fcol = TXT if r['active'] else DIM
        d.text((cols[0], y + 6), NAMES.get(r['obj'], r['obj']), font=F['tab_b' if r['current'] else 'tab'], fill=fcol)
        if r['temp'] is not None:
            if r['near'] is not None:
                d.text((cols[1], y + 6), f'{r["near"]:.1f} °C'.replace('.', ','), font=F['tab'], fill=DIM)
            d.text((cols[2], y + 6), f'{r["temp"]:.1f} °C'.replace('.', ','), font=F['tab'], fill=TXT)
            chip(d, cols[3], y + 2, LEVEL_TR[r['lv']], LEVEL_RGB[r['lv']], F['small_b'])
        d.text((cols[4], y + 6), r['res'], font=F['tab'], fill=fcol)


def overlay_box(img, text, f, cy, alpha=190):
    """Ortalanmis yari saydam kutuda bir ya da birden cok satir ('\n' ile)."""
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    lines = text.split('\n')
    lh = f.size + 14
    tw = max(d.textlength(ln, font=f) for ln in lines)
    x = (1280 - tw) / 2
    d.rounded_rectangle([x - 30, cy - 20, x + tw + 30, cy + lh * len(lines) + 12], radius=16,
                        fill=(0, 0, 0, alpha))
    for k, ln in enumerate(lines):
        lx = (1280 - d.textlength(ln, font=f)) / 2
        d.text((lx, cy + k * lh), ln, font=f, fill=(255, 255, 255, 255))
    return Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB')


def resistor(d, x, y0, y1, col, w=4):
    """Dikey zikzak direnc."""
    n = 6
    pts = [(x, y0)]
    seg = (y1 - y0) / (n + 1)
    for k in range(n):
        pts.append((x + (18 if k % 2 == 0 else -18), y0 + seg * (k + 0.5) + seg / 2))
    pts.append((x, y1))
    d.line(pts, fill=col, width=w)


def explain_card(step, nums, wrist_img=None):
    """Okuma zinciri aciklamasi. step: 1..6 (o adima kadar gosterilir)."""
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((80, 50), 'Sıcaklık verisi nasıl okunuyor? (5 V, 10 bit)', font=F['title'], fill=TXT)
    hi = (255, 170, 60)
    base = (200, 205, 215)
    x = 300
    # devre
    c1 = hi if step == 1 else base
    c2 = hi if step == 2 else base
    c3 = hi if step == 3 else base
    d.text((x - 30, 160), '5 V', font=F['mid_b'], fill=TXT)
    d.line([(x, 205), (x, 250)], fill=base, width=4)
    resistor(d, x, 250, 400, base)
    d.text((x + 40, 305), 'R sabit\n10 kΩ', font=F['tab'], fill=DIM)
    d.line([(x, 400), (x, 470)], fill=base, width=4)
    d.ellipse([x - 9, 461, x + 9, 479], fill=c2)
    d.line([(x, 470), (x + 210, 470)], fill=c2, width=4)
    d.rounded_rectangle([x + 210, 425, x + 400, 515], radius=12, outline=c3, width=4,
                        fill=(40, 44, 54))
    d.text((x + 236, 433), 'ADC 10 bit', font=F['tab_b'], fill=c3)
    if step >= 3:
        d.text((x + 236, 466), f'{nums["adc"]}', font=F['mid_b'], fill=hi if step == 3 else TXT)
    if step >= 2:
        d.text((x + 30, 525), f'V = {nums["v"]:.2f} V'.replace('.', ','), font=F['mid_b'],
               fill=hi if step == 2 else TXT)
    d.line([(x, 470), (x, 560)], fill=base, width=4)
    d.rectangle([x - 26, 560, x + 26, 720], outline=c1, width=5)
    d.line([(x - 50, 700), (x + 50, 580)], fill=c1, width=4)
    d.polygon([(x + 50, 580), (x + 32, 586), (x + 44, 598)], fill=c1)
    d.text((x + 70, 600), 'NTC (parmak ucu)\n10 kΩ @ 25 °C\nB = 3950', font=F['tab'], fill=c1 if step == 1 else DIM)
    d.line([(x, 720), (x, 800)], fill=base, width=4)
    for k, half in enumerate((40, 26, 12)):
        d.line([(x - half, 800 + k * 14), (x + half, 800 + k * 14)], fill=base, width=4)
    d.text((x - 30, 850), 'GND', font=F['tab'], fill=DIM)
    if wrist_img is not None:
        paste(img, wrist_img, 60, 900, 240, 180)
        d.text((310, 1040), 'ölçülen an: sağ parmak 85 °C\'lik küpe değiyor', font=F['small'], fill=DIM)

    steps = [
        ('Isı → direnç', 'NTC\'nin direnci sıcaklıkla değişir: 25 °C\'de 10 kΩ, ısındıkça düşer.',
         f'85 °C\'lik küpe değen parmak {nums["temp"]:.1f} °C\'de: ≈ {nums["r_true"] / 1000:.2f} kΩ'),
        ('Direnç → gerilim', 'Gerilim bölücü:  V = 5 V · R_NTC / (10 kΩ + R_NTC)',
         f'V = {nums["v"]:.2f} V'),
        ('Gerilim → sayı', '10 bit ADC:  sayı = V / 5 V · 1023', f'sayı = {nums["adc"]}'),
        ('Sayı → direnç (yazılım)', 'R_NTC = 10 kΩ · sayı / (1023 − sayı)', f'R_NTC = {nums["r"] / 1000:.2f} kΩ'),
        ('Direnç → sıcaklık', 'Beta denklemi:  1/T = 1/T₀ + ln(R/R₀) / B', f'T = {nums["temp"]:.1f} °C'),
        ('Sıcaklık → karar', f'İki parmağın ortalaması {nums["mean"]:.1f}'.replace('.', ',')
         + f' °C, sınır {nums["edge"]:g} °C',
         f'{nums["level"]} → {nums["action"]}'),
    ]
    y = 170
    for k, (head, body, val) in enumerate(steps, start=1):
        if k > step:
            break
        cur = k == step
        col = TXT if cur else DIM
        d.text((900, y), f'{k}. {head}', font=F['mid_b'], fill=hi if cur else col)
        d.text((940, y + 42), body, font=F['tab'], fill=col)
        d.text((940, y + 76), val.replace('.', ','), font=F['tab_b'], fill=(120, 220, 140) if cur else col)
        y += 128
    d.text((900, 960), 'Donanım (1–3): Gazebo\'daki fingertip_thermometer eklentisi', font=F['small'], fill=DIM)
    d.text((900, 990), 'Yazılım (4–6): ntc_converter ve thermal_pick node\'ları', font=F['small'], fill=DIM)
    return img


def frame(tl, over_img, wrist_img, t, tag=None, hook=None, caption=None, only=None):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    paste(img, over_img, 0, 80, 1280, 720)
    if wrist_img is not None:
        paste(img, wrist_img, 1280, 80, 640, 480)
    d.rectangle([0, 0, W, 80], fill=(10, 11, 14))
    d.text((24, 21), caption or tl.caption(t), font=F['cap'], fill=TXT)
    d.rounded_rectangle([1292, 90, 1292 + d.textlength('bilek kamerası', font=F['small_b']) + 20, 122],
                        radius=8, fill=(10, 11, 14))
    d.text((1302, 94), 'bilek kamerası', font=F['small_b'], fill=TXT)
    tip_panel(d, 1280, 560, 640, 520, tl, t)
    table(d, 0, 800, 1280, 280, tl, t, only=only)
    if tag:
        tw = d.textlength(tag, font=F['tag'])
        d.rounded_rectangle([1280 - tw - 44, 96, 1280 - 16, 96 + 46], radius=10, fill=(200, 50, 40))
        d.text((1280 - tw - 30, 103), tag, font=F['tag'], fill=(255, 255, 255))
    if hook:
        img = overlay_box(img, hook, F['hook2'] if '\n' in hook else F['hook'], 110)
    return img


def end_card(tl, t_end):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((140, 90), 'Sonuç: dokunarak hissetti, kademeye göre davrandı', font=F['title'], fill=TXT)
    cols = [140, 480, 660, 900, 1140, 1400]
    for c, h in zip(cols, ['Küp', 'Gerçek', 'Yanında', 'Dokununca', 'Kademe', 'Tepki']):
        d.text((c, 220), h, font=F['mid_b'], fill=DIM)
    errs, ok = [], 0
    rows = tl.rows(t_end)
    for k, r in enumerate(rows):
        y = 280 + k * 76
        true = TRUE_C.get(r['obj'])
        d.text((cols[0], y), NAMES.get(r['obj'], r['obj']), font=F['mid'], fill=TXT)
        d.text((cols[1], y), f'{true:.0f} °C' if true is not None else '-', font=F['mid'], fill=DIM)
        if r['temp'] is not None:
            if r['near'] is not None:
                d.text((cols[2], y), f'{r["near"]:.1f} °C'.replace('.', ','), font=F['mid'], fill=DIM)
            d.text((cols[3], y), f'{r["temp"]:.1f} °C'.replace('.', ','), font=F['mid'], fill=TXT)
            chip(d, cols[4], y - 4, LEVEL_TR[r['lv']], LEVEL_RGB[r['lv']], F['tab_b'])
            if true is not None:
                errs.append(abs(r['temp'] - true))
                ok += int(classify(true, tl.edges) == r['lv'])
        d.text((cols[5], y), r['res'], font=F['mid'], fill=TXT)
    emax = max(errs) if errs else float('nan')
    d.text((140, 760), (f'{ok}/{len(rows)} küp doğru kademede · dokununca en büyük fark {emax:.1f} °C '
                        '(termistör gibi ortama doğru sapma)').replace('.', ','),
           font=F['mid_b'], fill=(120, 220, 140))
    e = ' / '.join(f'{v:g}' for v in tl.edges)
    d.text((140, 820), f'Kademe sınırları {e} °C: geçici varsayım (dersin değerleri bekleniyor)',
           font=F['mid'], fill=DIM)
    d.text((140, 870), 'Sensör: parmak ucunda temaslı fingertip_thermometer (yeni Gazebo sensör tipi, '
           'kamera değil)', font=F['mid'], fill=DIM)
    d.text((140, 915), '20 mm\'den uzakta yalnız oda sıcaklığı, yanında hafif ısınma, dokununca ~1 s\'de '
           'nesnenin sıcaklığı', font=F['mid'], fill=DIM)
    d.text((140, 960), 'Okuma zinciri: NTC → 5 V gerilim bölücü → 10 bit ADC → Beta denklemi → °C',
           font=F['mid'], fill=DIM)
    d.text((140, 1030), 'rk6 · BLMU7619 Robot Teknolojileri · final projesi · ROS 2 Lyrical + Gazebo Jetty',
           font=F['small'], fill=DIM)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', default='~/rk6_video_raw')
    ap.add_argument('--out', default='~/rk6_video')
    ap.add_argument('--hook-obj', default='ocak')
    ap.add_argument('--speed', type=int, default=2)
    args, _ = ap.parse_known_args()
    raw, out = os.path.expanduser(args.raw), os.path.expanduser(args.out)
    over, o_t, wrist, w_t, temps, events, tips, chain = load(raw)
    tl = Timeline(temps, events, tips, chain)
    fdir = os.path.join(out, 'frames')
    if os.path.isdir(fdir):
        shutil.rmtree(fdir)
    os.makedirs(fdir)
    src_dt = (o_t[-1] - o_t[0]) / max(len(o_t) - 1, 1)
    print(f'{len(over)} genel bakis karesi ({1 / src_dt:.1f} Hz), {len(wrist)} bilek, {len(events)} olay')

    n = [0]
    cache = {}

    def imread(p):
        if p not in cache:
            if len(cache) > 64:
                cache.clear()
            cache[p] = cv2.imread(p)
        return cache[p]

    def emit(img):
        img.save(os.path.join(fdir, f'{n[0]:06d}.jpg'), quality=92)
        n[0] += 1

    def wrist_at(t):
        i = bisect.bisect_right(w_t, t) - 1
        return imread(wrist[i]) if i >= 0 else None

    def src_range(t0, t1):
        return [i for i, tt in enumerate(o_t) if t0 <= tt <= t1]

    # ses isaretleri: videodaki an (s) ve olay; mix_audio bunlardan ses izini uretir
    cues = []

    def cue(kind, **kw):
        cues.append(dict(t=round(n[0] / FPS, 3), kind=kind, **kw))

    # 'touch' olayi dokunma hareketinin basladigi an; tik sesi gercek temasa (TEMAS cipi) baglanir
    contact_on = [b['t'] for a, b in zip(tips, tips[1:]) if b['contact'] and not a['contact']]

    def cue_events(t0, t1):
        """Kayittaki (t0, t1] araligindaki olaylari o anki video zamanina isaretle."""
        for tc in contact_on:
            if t0 < tc <= t1:
                cue('dokun')
        for e in events:
            if not t0 < e['t'] <= t1:
                continue
            if e['type'] == 'decision':
                cue('reddet' if e['action'] == 'reddet' else 'karar', obj=e.get('obj'), level=e['level_i'])
            elif e['type'] == 'released':
                cue('birak', obj=e.get('obj'))

    # 1. acilis (A): hook nesnesine dokunma ani ve birakma, gercek hiz
    dec = next(e for e in events if e['type'] == 'decision' and e.get('obj') == args.hook_obj)
    rej = next((e for e in events if e['type'] == 'reject' and e.get('obj') == args.hook_obj), dec)
    # karar anindan onceki 0.3 s'nin medyani (tek ornek ADC gurultusuyle +-1 oynar)
    ts, vs = tl.chain.get(('right', 'adc'), ([], []))
    win = [v for t_, v in zip(ts, vs) if dec['t'] - 0.3 <= t_ <= dec['t']]
    adc_r = float(np.median(win)) if win else tl.chain_at('right', 'adc', dec['t'])
    from rk6_thermal.ntc import NtcCircuit as _N
    temp_r = _N().temp_from_adc(int(round(adc_r)))
    # sayi panelle ayni hassasiyette (82,7); 83 yazinca acilista uc farkli sayi gorunuyordu
    temp_txt = f'{temp_r:.1f}'.replace('.', ',')
    hook = f'Sağ parmak {adc_r:.0f} okudu.\nBu, {temp_txt} °C demek.'
    # ust seritte iki parmak ortalamasi (82,6) yazmasin; tablo yalniz bu kupu gostersin
    hook_cap = f'{NAMES.get(args.hook_obj, args.hook_obj)}: {LEVEL_TR[dec["level_i"]]} → bırakıyor, elini çekiyor'
    out_per_src = FPS * src_dt     # gercek hiz icin her kaynak kare kac kez
    t_prev = dec['t'] - 0.4 - 1e-6
    for i in src_range(dec['t'] - 0.4, rej['t'] + 2.2):
        cue_events(t_prev, o_t[i])
        t_prev = o_t[i]
        img = frame(tl, imread(over[i]), wrist_at(o_t[i]), o_t[i], hook=hook, caption=hook_cap,
                    only=args.hook_obj)
        for _ in range(max(1, round(out_per_src))):
            emit(img)

    # 2. aciklama: ayni anin gercek sayilariyla okuma zinciri
    from rk6_thermal.ntc import NtcCircuit
    c = NtcCircuit()
    adc_i = int(round(adc_r))
    v = adc_i / c.adc_max * c.adc_vref
    edges = tl.edges
    lv = dec['level_i']
    nums = {'adc': adc_i, 'v': v, 'r': c.r_fixed * v / (c.supply_v - v), 'temp': c.temp_from_adc(adc_i),
            'r_true': c.r_ntc(temp_r), 'mean': dec['temp'],
            'edge': edges[lv - 1] if lv > 0 else edges[0], 'level': LEVEL_TR[lv],
            'action': 'bırak, eli çek' if dec['action'] == 'reddet' else 'al, taşı'}
    w_img = wrist_at(dec['t'])
    for step in range(1, 7):
        card = explain_card(step, nums, w_img)
        cue('adim', step=step)
        # her adim okunabilsin diye 4,5 s (onceden 2,6 s), son adim 6 s
        for _ in range(int(FPS * (4.5 if step < 6 else 6.0))):
            emit(card)
    n_hook = n[0]

    # 2. tam tur, speed kat hiz
    t_start = next(e['t'] for e in events if e['type'] == 'start') - 0.5
    t_end = next((e['t'] for e in events if e['type'] == 'end'), o_t[-1]) + 1.0
    step = max(1, round(args.speed / out_per_src))      # 15 Hz kaynak, 30 fps, 2x -> her kare bir kez
    rng = src_range(t_start, t_end)[::1 if out_per_src * 1 >= args.speed else step]
    t_prev = t_start - 1e-6
    for k, i in enumerate(rng):
        cue_events(t_prev, o_t[i])
        t_prev = o_t[i]
        intro = 'Baştan: 6 küp, 5 kademe' if n[0] - n_hook < FPS * 2.5 else None
        emit(frame(tl, imread(over[i]), wrist_at(o_t[i]), o_t[i], tag=f'{args.speed}× hız', hook=intro))
    # 3. sonuc karti
    card = end_card(tl, t_end)
    cue('sonuc')
    for _ in range(FPS * 12):      # tablo + 4 satir dipnot icin 12 s (onceden 7 s)
        emit(card)
    with open(os.path.join(out, 'cues.json'), 'w', encoding='utf-8') as f:
        json.dump({'duration': n[0] / FPS, 'cues': cues}, f, ensure_ascii=False, indent=1)
    print(f'{n[0]} kare ({n[0] / FPS:.1f} s) -> {fdir}; {len(cues)} ses isareti -> cues.json')


if __name__ == '__main__':
    main()
