#!/usr/bin/env python3
"""compose_video: demo_recorder'in ham kaydini (~/rk6_video_raw) 1920x1080, 30 fps video
karelerine cevirir (~/rk6_video/frames/%06d.jpg). Kodlama (H.264) ffmpeg ile ayrica yapilir.

Kurgu (B acilisi, parmak ucu surumu; KURGU-NOTU.md):
  1. Acilis (gercek hiz, ~5 s): parmaklar 85 C'lik kupun iki yaninda (8.5 mm), okuma yavasca
     yukseliyor; parmaklar kapanir, okuma ~82 C'ye cikar, robot birakip elini ceker.
     Yazi: "Uzakta X °C · yanında Y °C" / "dokununca Z °C → bıraktı."
  2. Tam tur (2x hiz): 6 kup; yaklas, dokun, hisset, tepki. Ilk 2.5 s "Baştan: 6 küp, 5 kademe".
  3. Sonuc karti (7 s): yaninda ve dokununca okunan degerler, kademeler.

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
    temps, events, tips = [], [], []
    with open(os.path.join(raw, 'log.jsonl'), encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            {'temp': temps, 'tip': tips}.get(r['kind'], events).append(r)
    for lst in (temps, events, tips):
        lst.sort(key=lambda r: r['t'])
    return over, o_t, wrist, w_t, temps, events, tips


class Timeline:
    def __init__(self, temps, events, tips=()):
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
            return f'{n}: üstüne gidiliyor (parmak uzakta: nesneyi hissetmiyor, okuma oda sıcaklığına dönüyor)'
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
    # son 15 s grafik
    gx0, gy0, gx1, gy1 = x0 + 30, y0 + 350, x0 + w - 30, y0 + h - 30
    d.rectangle([gx0, gy0, gx1, gy1], outline=(60, 64, 72))
    d.text((gx0 + 8, gy0 + 6), 'son 15 s', font=F['small'], fill=DIM)
    ts, vs = tl.history(t, 15.0)
    if len(ts) > 1:
        pts = [(gx0 + (tt - (t - 15.0)) / 15.0 * (gx1 - gx0),
                gy1 - (min(max(v, lo), hi) - lo) / (hi - lo) * (gy1 - gy0)) for tt, v in zip(ts, vs)]
        d.line(pts, fill=col, width=3)


def table(d, x0, y0, w, h, tl, t):
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=PANEL)
    cols = [x0 + 24, x0 + 300, x0 + 470, x0 + 650, x0 + 860]
    for c, lab in zip(cols, ['Küp', 'Yanında', 'Dokununca', 'Kademe', 'Tepki']):
        d.text((c, y0 + 12), lab, font=F['small_b'], fill=DIM)
    rh = (h - 46) / 6
    for k, r in enumerate(tl.rows(t)):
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


def frame(tl, over_img, wrist_img, t, tag=None, hook=None):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    paste(img, over_img, 0, 80, 1280, 720)
    if wrist_img is not None:
        paste(img, wrist_img, 1280, 80, 640, 480)
    d.rectangle([0, 0, W, 80], fill=(10, 11, 14))
    d.text((24, 21), tl.caption(t), font=F['cap'], fill=TXT)
    d.rounded_rectangle([1292, 90, 1292 + d.textlength('bilek kamerası', font=F['small_b']) + 20, 122],
                        radius=8, fill=(10, 11, 14))
    d.text((1302, 94), 'bilek kamerası', font=F['small_b'], fill=TXT)
    tip_panel(d, 1280, 560, 640, 520, tl, t)
    table(d, 0, 800, 1280, 280, tl, t)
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
    d.text((140, 990), 'rk6 · BLMU7619 Robot Teknolojileri · final projesi · ROS 2 Lyrical + Gazebo Jetty',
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
    over, o_t, wrist, w_t, temps, events, tips = load(raw)
    tl = Timeline(temps, events, tips)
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

    # 1. acilis (B): hook nesnesinin yakin alan -> dokunma -> birakma anlari, gercek hiz
    dec = next(e for e in events if e['type'] == 'decision' and e.get('obj') == args.hook_obj)
    touch = next(e for e in events if e['type'] == 'touch' and e.get('obj') == args.hook_obj)
    rej = next((e for e in events if e['type'] == 'reject' and e.get('obj') == args.hook_obj), dec)

    def c0(v):
        return f'{v:.0f}'.replace('-0', '0')
    # "uzakta" degeri yazilmaz: parmakta onceki kupten kalan isi olabilir (olculen 23.5 C)
    hook = (f'Yanında {c0(dec["near"])} °C · dokununca {c0(dec["temp"])} °C\n→ '
            + ('bıraktı.' if dec['action'] == 'reddet' else 'aldı.'))
    out_per_src = FPS * src_dt     # gercek hiz icin her kaynak kare kac kez
    for i in src_range(touch['t'] - 1.4, rej['t'] + 2.0):
        img = frame(tl, imread(over[i]), wrist_at(o_t[i]), o_t[i], hook=hook)
        for _ in range(max(1, round(out_per_src))):
            emit(img)
    n_hook = n[0]

    # 2. tam tur, speed kat hiz
    t_start = next(e['t'] for e in events if e['type'] == 'start') - 0.5
    t_end = next((e['t'] for e in events if e['type'] == 'end'), o_t[-1]) + 1.0
    step = max(1, round(args.speed / out_per_src))      # 15 Hz kaynak, 30 fps, 2x -> her kare bir kez
    rng = src_range(t_start, t_end)[::1 if out_per_src * 1 >= args.speed else step]
    for k, i in enumerate(rng):
        intro = 'Baştan: 6 küp, 5 kademe' if n[0] - n_hook < FPS * 2.5 else None
        emit(frame(tl, imread(over[i]), wrist_at(o_t[i]), o_t[i], tag=f'{args.speed}× hız', hook=intro))
    # 3. sonuc karti
    card = end_card(tl, t_end)
    for _ in range(FPS * 7):
        emit(card)
    print(f'{n[0]} kare ({n[0] / FPS:.1f} s) -> {fdir}')


if __name__ == '__main__':
    main()
