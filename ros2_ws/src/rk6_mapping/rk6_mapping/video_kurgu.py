#!/usr/bin/env python3
"""video_kurgu: Soru 2 demo videosunun karelerini uretir (1920x1080, 30 fps JPEG) ve ses isaretlerini
(cues.json) yazar. Kodlama (H.264 + AAC) Windows'taki ffmpeg ile ayrica yapilir (video/KURGU-NOTU.md).

Girdi:
  --raw     video_kaydedici kaydi (~/rk6_q2_video_raw): /map, /odom, /scan, kesif yolu, ustten Gazebo
  --kosu    bu kosunun cikti dizini (~/rk6_q2_video): harita.yaml (harita_kaydet), kesif.log
  --sonuc   rapor/sonuclar (soru2_harita.yaml, soru2_kesif_metrikler.csv, soru2_param_metrikler.csv,
            soru2_kesif_ozeti.md, soru2_param_haritalar/; varsa soru2_k5/soru2_harita.yaml)
Kurgu (secilen acilis A):
  1. Acilis: rapordaki bitmis harita (rapor kosusu) gercek planin ustunde; "%.. dogru" ve hemen altinda
     duvar / bos alan IoU; sagda kisa renk anahtari. Sonra harita griye (bilinmeyen) doner, robot baslangicta;
     kopru yazisi.
  2. Algoritma (5 adim): ilk taramanin gercek isinlari; Bresenham ile bos, uc hucre dolu, menzil disi isin,
     bilinmeyen (-1) ve log-odds sinirlama.
  3. Kesif (hizlandirilmis, carpan ekranda): solda ustten Gazebo, sagda canli /map + yol + hedef.
  4. Parametre karti: 0,05 / 0,10 / 0,20 m haritalari, duvar ve bos alan IoU.
  5. Sonuc karti: kayit (.pgm/.yaml) ve ozet sayilar.
Okuma hizi: sabit kart adimlarinin (acilis, gri kopru, algoritma adimlari, parametre ve sonuc karti) suresi
o adimda ekrana yeni gelen metnin kelime sayisindan hesaplanir (en fazla OKUMA_HIZI kelime/s; Kurgu.kart).
Kelime sayimi kelime_say ile; adim adim dokum kaynaklar.json 'okuma' altina yazilir. Kesif bolumu hareketli
oldugu icin bu sayimin disindadir.
Videodaki her sayi kayittan ya da rapor/sonuclar dosyalarindan okunur (koddaki sabit sayi yok).
Rapor kosusu (soru2_kesif_ozeti.md) bu videonun kosusuyla ayniysa (sure, yol, hedef sayisi ayni) video
tek kosu anlatir; degilse iki kosu ayri ayri etiketlenir. Kesifte 'sinir temizlenmedi -> baska bakis
noktasindan tekrar' olayi bir kez kisa etiketle gosterilir (kume merkezi ve yeni bakis noktasi haritada).
"""
import argparse
import bisect
import csv
import glob
import json
import math
import os
import re
import shutil

import cv2
import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

from . import layout as L
from .evaluate import evaluate_file, golge_sayilari
from .grid import LogOddsGrid, bresenham, grazing_filter, mask_beams
from .map_io import load_map
from .metrics import LEGEND, compare, overlay_image
from .paths import default_layout, package_root, results_dir

W, H, FPS = 1920, 1080, 30
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_M = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
BG = (17, 19, 24)
PANEL = (28, 31, 38)
TXT = (235, 237, 240)
DIM = (150, 155, 165)
ACC = (255, 170, 60)      # vurgu (turuncu)
UNK = (96, 101, 112)      # bilinmeyen hucre
FREE = (236, 238, 242)    # bos hucre
OCC = (12, 12, 16)        # dolu hucre
ROBOT = (60, 205, 120)
RETRY = (120, 220, 255)   # yeniden deneme etiketi (acik mavi)
RETRY_S = 3.0             # yeniden deneme etiketinin ekranda kalma suresi (video s)
TRAIL = (70, 150, 255)
GOAL = (255, 150, 40)

OKUMA_HIZI = 3.0          # sabit kart adiminda okunacak metin: en fazla bu kadar kelime/s
OKUMA_PAYI = 1            # her adima eklenen kare (oran sinirin hemen altinda kalsin)

_FC = {}
_OKU = None               # liste iken text() cizdigi metni buraya da ekler (Kurgu.kart sayimi)


def kelime_say(s):
    """Okunacak kelime sayisi: boslukla ayrilan, icinde harf ya da rakam olan her parca. Sayilar ve
    birimler sayilir ('415', 's', '0,894'); yalniz isaretten olusan parcalar ('·', '+=', '/', '→') sayilmaz."""
    return sum(1 for tok in str(s).split() if any(ch.isalnum() for ch in tok))


def okuma_karesi(kelime, fps=None, hiz=None, pay=None):
    """kelime sayisi kadar metnin en fazla 'hiz' kelime/s ile okunmasi icin gereken kare sayisi."""
    fps = FPS if fps is None else fps
    hiz = OKUMA_HIZI if hiz is None else hiz
    pay = OKUMA_PAYI if pay is None else pay
    return int(math.ceil(kelime * fps / hiz - 1e-9)) + pay


def font(size, bold=False, mono=False):
    k = (size, bold, mono)
    if k not in _FC:
        path = FONT_M if mono and os.path.exists(FONT_M) else (FONT_B if bold else FONT)
        _FC[k] = ImageFont.truetype(path, size)
    return _FC[k]


def tr(v, nd):
    """Ondalik virgullu sayi."""
    return f'{v:.{nd}f}'.replace('.', ',').replace('-', '−')


def tr_int(n):
    s = f'{int(n):,}'.replace(',', ' ')
    return s


def text(d, xy, s, size, color=TXT, bold=False, max_w=None, anchor='la', mono=False):
    """Metni yazar; max_w verilirse sigana kadar kuculur (tasma olmasin)."""
    if _OKU is not None:
        _OKU.append(s)
    f = font(size, bold, mono)
    if max_w:
        while d.textlength(s, font=f) > max_w and size > 12:
            size -= 1
            f = font(size, bold, mono)
    d.text(xy, s, font=f, fill=color, anchor=anchor)
    return d.textlength(s, font=f)


# ----------------------------------------------------------------------------------------- veri
def read_csv_row(path, key_col, key):
    with open(path, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row[key_col] == key:
                return {k: (float(v) if re.fullmatch(r'-?[\d.]+(e-?\d+)?|nan', v or '') else v)
                        for k, v in row.items()}
    raise KeyError(f'{path}: {key} yok')


def read_csv_all(path):
    with open(path, encoding='utf-8') as f:
        return {row['ayar']: {k: (float(v) if re.fullmatch(r'-?[\d.]+(e-?\d+)?|nan', v or '') else v)
                              for k, v in row.items()} for row in csv.DictReader(f)}


def rapor_kosusu(md_path):
    """soru2_kesif_ozeti.md'den rapor kosusunun adi (basliktaki kayit `kN`), suresi, yolu, hedef sayisi."""
    txt = open(md_path, encoding='utf-8').read()
    ad = re.search(r'kayıt `(\w+)`', txt)
    sure = re.search(r'\| Keşif süresi \(simülasyon\) \| ([\d.]+) s', txt)
    yol = re.search(r'\| Kat edilen yol \| ([\d.]+) m', txt)
    hedef = re.search(r'\| Ulaşılan sınır hedefi \| (\d+)', txt)
    return {'ad': ad.group(1) if ad else '?', 'sure': float(sure.group(1)), 'yol': float(yol.group(1)),
            'hedef': int(hedef.group(1))}


def kayit_bitis(kayit):
    """Kesif dugumunun bitis satirindan sure / yol / hedef (yoksa None)."""
    final = next((m for _, m in reversed(kayit.logs) if 'KESIF TAMAMLANDI' in m), '')
    m = re.search(r'sure (\d+) s \(sim\), yol ([\d.]+) m, ulasilan hedef (\d+)', final)
    if not m:
        return None
    return {'sure': int(m.group(1)), 'yol': float(m.group(2)), 'hedef': int(m.group(3))}


def ayni_kosu(rk, kb):
    return (kb is not None and abs(rk['sure'] - kb['sure']) < 0.5 and abs(rk['yol'] - kb['yol']) < 0.05
            and rk['hedef'] == kb['hedef'])


RETRY_RE = re.compile(r'sinir temizlenmedi -> baska bakis noktasindan tekrar \(deneme (\d+)/(\d+)\): kume merkezi '
                      r'\(([-\d.]+), ([-\d.]+)\), bakis \(([-\d.]+), ([-\d.]+)\)')
GIVEUP_RE = re.compile(r'sinir gozlenemez sayildi .*kume merkezi \(([-\d.]+), ([-\d.]+)\)')


def tekrar_olayi(kayit, secim=None):
    """Videoda bir kez gosterilecek yeniden deneme. secim (x, y) verilirse kume merkezi ona en yakin deneme.
    Verilmezse: sonrasinda ayni kume (0.6 m) icin baska deneme ya da vazgecme olmayan (basarili) ve kucuk
    (en fazla 12 hedef hucreli: oda girisi degil, engel arkasi) ilk deneme; yoksa ilk basarili; yoksa ilk.
    Donus: (t, bilgi dict) ya da None."""
    ev = []
    for t, m in kayit.logs:
        mm = RETRY_RE.search(m)
        if mm:
            mh = re.search(r'gorulen hedef (\d+)/(\d+)', m)
            ev.append((t, {'deneme': int(mm.group(1)), 'en_fazla': int(mm.group(2)),
                           'hedef_sayisi': int(mh.group(2)) if mh else 0,
                           'kume': (float(mm.group(3)), float(mm.group(4))),
                           'bakis': (float(mm.group(5)), float(mm.group(6))), 'satir': m}))
    later = []    # (t, kume merkezi): sonraki denemeler ve vazgecmeler
    for t, m in kayit.logs:
        mm = RETRY_RE.search(m)
        mg = GIVEUP_RE.search(m)
        if mm:
            later.append((t, (float(mm.group(3)), float(mm.group(4)))))
        elif mg:
            later.append((t, (float(mg.group(1)), float(mg.group(2)))))
    if not ev:
        return None
    if secim is not None:
        return min(ev, key=lambda te: math.hypot(te[1]['kume'][0] - secim[0], te[1]['kume'][1] - secim[1]))
    ok = [(t, e) for t, e in ev
          if not any(t2 > t and math.hypot(x2 - e['kume'][0], y2 - e['kume'][1]) < 0.6 for t2, (x2, y2) in later)]
    small = [te for te in ok if te[1]['hedef_sayisi'] <= 12]
    return (small or ok or ev)[0]


class Kayit:
    """video_kaydedici ham kaydi."""

    def __init__(self, raw):
        self.raw = raw
        self.odom, self.scans, self.paths, self.maps, self.logs = [], [], [], [], []
        self.done_t = None
        self.cam_info = None
        with open(os.path.join(raw, 'log.jsonl'), encoding='utf-8') as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                k = r['kind']
                if k == 'odom':
                    self.odom.append((r['t'], r['x'], r['y'], r['yaw']))
                elif k == 'scan':
                    self.scans.append(r)
                elif k == 'yol':
                    if r['pts']:
                        self.paths.append((r['t'], r['pts']))
                elif k == 'map':
                    self.maps.append((r['t'], r['dosya']))
                elif k == 'kesif_log':
                    self.logs.append((r['t'], r['msg']))
                elif k == 'bitti' and self.done_t is None:
                    self.done_t = r['t']
                elif k == 'bilgi' and 'kamera' in r:
                    self.cam_info = r['kamera']
        for lst in (self.odom, self.scans, self.paths, self.maps, self.logs):
            lst.sort(key=lambda r: r[0] if isinstance(r, tuple) else r['t'])
        self.ot = np.array([o[0] for o in self.odom])
        self.oxy = np.array([[o[1], o[2]] for o in self.odom])
        seg = np.r_[0.0, np.hypot(*np.diff(self.oxy, axis=0).T)] if len(self.oxy) > 1 else np.zeros(1)
        self.ocum = np.cumsum(seg)
        self.pt = [p[0] for p in self.paths]
        self.mt = [m[0] for m in self.maps]
        self.st = [s['t'] for s in self.scans]
        cams = sorted(glob.glob(os.path.join(raw, 'ust', '*.jpg')))
        self.cams = cams
        self.ct = [int(os.path.basename(p)[:-4]) * 1e-9 for p in cams]
        n = self.scans[0]['n'] if self.scans else 0
        self.scan_data = (np.fromfile(os.path.join(raw, 'scans.f32'), dtype=np.float32).reshape(-1, n)
                          if n else np.zeros((0, 0), np.float32))
        self._map_cache = {}

    def pose(self, t):
        i = int(np.searchsorted(self.ot, t, side='right')) - 1
        i = min(max(i, 0), len(self.odom) - 1)
        return self.odom[i][1:]

    def dist(self, t):
        i = int(np.searchsorted(self.ot, t, side='right')) - 1
        return float(self.ocum[max(i, 0)])

    def map_at(self, t):
        i = bisect.bisect_right(self.mt, t) - 1
        if i < 0:
            return None, None
        name = self.maps[i][1]
        if name not in self._map_cache:
            if len(self._map_cache) > 8:
                self._map_cache.clear()
            self._map_cache[name] = np.load(os.path.join(self.raw, 'maps', name))
        return self._map_cache[name], i

    def path_at(self, t):
        i = bisect.bisect_right(self.pt, t) - 1
        return self.paths[i][1] if i >= 0 else None

    def cam_at(self, t):
        i = bisect.bisect_right(self.ct, t) - 1
        return self.cams[i] if i >= 0 else (self.cams[0] if self.cams else None)

    def goal_events(self, tol):
        """Hedefe ulasma anlari: kesif dugumunun kurali (robot hedefin 'tol' yakininda) kayittan."""
        events = []
        goals = []    # (t_yayin, (gx, gy)) hedef degistikce
        for t, pts in self.paths:
            g = tuple(pts[-1])
            if not goals or math.hypot(g[0] - goals[-1][1][0], g[1] - goals[-1][1][1]) > 1e-6:
                goals.append((t, g))
        for k, (t0, g) in enumerate(goals):
            t1 = goals[k + 1][0] if k + 1 < len(goals) else (self.done_t or self.ot[-1]) + 1.0
            sel = (self.ot >= t0) & (self.ot <= t1)
            if not sel.any():
                continue
            d = np.hypot(self.oxy[sel, 0] - g[0], self.oxy[sel, 1] - g[1])
            j = np.nonzero(d < tol)[0]
            if j.size:
                te = float(self.ot[sel][j[0]])
                if not events or te - events[-1][0] > 0.05:
                    events.append((te, g))
        return events


# ------------------------------------------------------------------------------- harita cizimi
def occ_rgb(data, continuous=False):
    """OccupancyGrid (satir 0 altta) -> RGB (satir 0 ustte). continuous: deger -> gri ton."""
    d = np.asarray(data).astype(np.int16)
    img = np.empty(d.shape + (3,), np.uint8)
    img[:] = UNK
    if continuous:
        known = d >= 0
        p = np.clip(d, 0, 100) / 100.0
        for c in range(3):
            img[..., c] = np.where(known, (FREE[c] * (1 - p) + OCC[c] * p).astype(np.uint8), UNK[c])
    else:
        img[(d >= 0) & (d <= 25)] = FREE
        img[d >= 65] = OCC
    return np.flipud(img)


class Panel:
    """Dunya (m) -> panel pikseli. Panel, haritanin [x0, x1] x [y0, y1] bolgesini gosterir."""

    def __init__(self, px, py, pw, ph, x0, y0, x1, y1):
        self.px, self.py, self.pw, self.ph = px, py, pw, ph
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.sx = pw / (x1 - x0)
        self.sy = ph / (y1 - y0)

    def w2p(self, x, y):
        return self.px + (x - self.x0) * self.sx, self.py + (self.y1 - y) * self.sy

    def grid_img(self, rgb_top, origin, res):
        """Satir 0 ustte RGB izgara goruntusunu paneldeki bolgeye kirpip olcekler."""
        h = rgb_top.shape[0]
        c0 = int(round((self.x0 - origin[0]) / res))
        c1 = int(round((self.x1 - origin[0]) / res))
        r_top = h - int(round((self.y1 - origin[1]) / res))
        r_bot = h - int(round((self.y0 - origin[1]) / res))
        crop = rgb_top[max(r_top, 0):r_bot, max(c0, 0):c1]
        return Image.fromarray(cv2.resize(crop, (self.pw, self.ph), interpolation=cv2.INTER_NEAREST))


def draw_robot(d, pan, x, y, yaw, r_m=0.2, color=ROBOT):
    cx, cy = pan.w2p(x, y)
    r = max(r_m * pan.sx, 7)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color, outline=(10, 40, 20), width=2)
    hx, hy = cx + 1.6 * r * math.cos(yaw), cy - 1.6 * r * math.sin(yaw)
    d.line([cx, cy, hx, hy], fill=(10, 40, 20), width=3)


def draw_goal(d, pan, g):
    cx, cy = pan.w2p(*g)
    r = 11
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GOAL, width=4)
    d.line([cx - r - 5, cy, cx + r + 5, cy], fill=GOAL, width=2)
    d.line([cx, cy - r - 5, cx, cy + r + 5], fill=GOAL, width=2)


def swatch(d, x, y, color, label, size=22, fs=22, outline=(90, 95, 105), shape='rect'):
    if shape == 'rect':
        d.rectangle([x, y, x + size, y + size], fill=color, outline=outline)
    elif shape == 'line':
        d.line([x, y + size // 2, x + size + 8, y + size // 2], fill=color, width=4)
    elif shape == 'circle':
        d.ellipse([x, y, x + size, y + size], fill=color, outline=(10, 40, 20), width=2)
    elif shape == 'ring':
        d.ellipse([x + 2, y + 2, x + size - 2, y + size - 2], outline=color, width=4)
    w = text(d, (x + size + 14 if shape != 'line' else x + size + 20, y + size // 2), label, fs, TXT,
             anchor='lm')
    return x + size + 14 + w + 34


# --------------------------------------------------------------------------------------- kurgu
class Kurgu:
    def __init__(self, a):
        self.a = a
        self.out = os.path.expanduser(a.out)
        self.fdir = os.path.join(self.out, 'frames')
        if os.path.isdir(self.fdir):
            shutil.rmtree(self.fdir)
        os.makedirs(self.fdir)
        self.n = 0
        self.cues = []
        self.last_path = None
        self.sources = {}   # videodaki sayi -> kaynak (KURGU-NOTU icin)
        self.okuma = []     # sabit kart adimlari: kelime, sure, kelime/s
        self._gorulen = {}  # bolum -> o bolumde daha once ekrana gelmis metinler

    def emit(self, img, repeat=1):
        p = os.path.join(self.fdir, f'{self.n:06d}.jpg')
        img.convert('RGB').save(p, quality=92)
        self.n += 1
        for _ in range(repeat - 1):
            q = os.path.join(self.fdir, f'{self.n:06d}.jpg')
            shutil.copyfile(p, q)
            self.n += 1

    def kart(self, bolum, ad, ciz, en_az_s=0.0):
        """Sabit kart adimi. ciz() goruntuyu dondurur; cizerken text() ile yazilan ve bu bolumde daha once
        ekrana gelmemis metnin kelime sayisi sayilir, adim en fazla OKUMA_HIZI kelime/s olacak kadar
        (en az en_az_s) ekranda tutulur. Donus: (goruntu, kare sayisi)."""
        global _OKU
        _OKU = []
        try:
            img = ciz()
            metin = _OKU
        finally:
            _OKU = None
        gorulen = self._gorulen.setdefault(bolum, set())
        yeni = [s for s in metin if s not in gorulen]
        gorulen.update(metin)
        kelime = sum(kelime_say(s) for s in yeni)
        kare = max(okuma_karesi(kelime), int(round(en_az_s * FPS)))
        self.okuma.append({'bolum': bolum, 'adim': ad, 't0': round(self.n / FPS, 3), 'kelime': kelime,
                           'kare': kare, 'sure_s': round(kare / FPS, 3),
                           'kelime_s': round(kelime * FPS / kare, 3), 'yeni_metin': yeni})
        self.emit(img, repeat=kare)
        return img, kare

    def cue(self, kind, **kw):
        self.cues.append(dict(t=round(self.n / FPS, 3), kind=kind, **kw))

    def src(self, key, value, where):
        self.sources[key] = {'deger': value, 'kaynak': where}


def canvas():
    img = Image.new('RGB', (W, H), BG)
    return img, ImageDraw.Draw(img)


def header(d, title, tag=None):
    d.rectangle([0, 0, W, 92], fill=PANEL)
    text(d, (48, 46), title, 34, TXT, bold=True, anchor='lm', max_w=W - 420)
    if tag:
        f = font(30, True)
        tw = d.textlength(tag, font=f)
        d.rounded_rectangle([W - 60 - tw - 30, 22, W - 48, 70], radius=10, fill=ACC)
        d.text((W - 48 - 15 - tw, 46), tag, font=f, fill=BG, anchor='lm')


# ------------------------------------------------------------------------------ 1. acilis (A)
def acilis(k, son, kayit, harita_cfg, rk, ayni):
    a = k.a
    data, labels, vis, res, origin, r = evaluate_file(os.path.join(son, 'soru2_harita.yaml'), a.ortam)
    row = read_csv_row(os.path.join(son, 'soru2_kesif_metrikler.csv'), 'ayar', 'soru2_harita.yaml')
    # yeniden hesaplanan metrikler dosyadakiyle ayni olmali (ayni harita, ayni tanim)
    for key in ('dogruluk', 'dolu_iou', 'bos_iou'):
        if abs(r[key] - row[key]) > 5e-5:
            raise SystemExit(f'{key}: yeniden hesap {r[key]:.4f}, dosya {row[key]:.4f} farkli')
    acc_txt = tr(100 * row['dogruluk'], 1)
    # 3 basamak: k7'de bos IoU 0.9963 iki basamakta '1,00' (kusursuz gibi) gorunuyordu
    iou_d, iou_b = tr(row['dolu_iou'], 3), tr(row['bos_iou'], 3)
    k.src('acilis dogruluk', f'%{acc_txt}', f'soru2_kesif_metrikler.csv dogruluk = {row["dogruluk"]}')
    k.src('acilis duvar IoU', iou_d, f'soru2_kesif_metrikler.csv dolu_iou = {row["dolu_iou"]}')
    k.src('acilis bos IoU', iou_b, f'soru2_kesif_metrikler.csv bos_iou = {row["bos_iou"]}')

    ov = (overlay_image(data, labels, vis) * 255).astype(np.uint8)
    ov = np.flipud(ov)
    pan = Panel(70, 178, 1170, 858, -0.5, -0.5, 14.5, 10.5)
    ov_img = pan.grid_img(ov, origin, res)
    gray = Image.new('RGB', (pan.pw, pan.ph), UNK)
    sx, sy, syaw = kayit.pose(kayit.ot[0])

    def base(map_img):
        img, d = canvas()
        img.paste(map_img, (pan.px, pan.py))
        d.rectangle([pan.px - 2, pan.py - 2, pan.px + pan.pw + 1, pan.py + pan.ph + 1], outline=(60, 64, 74), width=2)
        return img, d

    # Renk anahtari (kisa): turuncu (gorulebilir dolu, haritada bilinmeyen) ile mor (gercekte dolu, haritada
    # bos) ayni satirda: ikisi de haritanin dolu isaretlemedigi gercek dolu hucre (overlay_image'da mor,
    # turuncunun ustune cizilir). 'dis_bilinen' rengi bu haritada yok (dis_bolgede_bilinen = 0).
    legend = [(('dogru_dolu',), 'Doğru dolu'),
              (('dogru_bos',), 'Doğru boş'),
              (('kacirilan_dolu', 'yanlis_bos'), 'Kaçırılan dolu'),
              (('yanlis_dolu',), 'Yanlış dolu'),
              (('bilinmeyen',), 'Bilinmeyen boş'),
              (('gorulemez_dolu',), 'Engel içi'),
              (('degerlendirme_disi',), 'Bina dışı')]
    if row.get('dis_bolgede_bilinen', 0):
        legend.append((('dis_bilinen',), 'Bina dışında boş'))
    n_fade = int(FPS * 0.6)

    def kart_acilis(map_img):
        img, d = base(map_img)
        text(d, (70, 62), f'Gerçek planla hücre hücre: %{acc_txt} doğru', 60, TXT, bold=True, anchor='lm',
             max_w=W - 140)
        text(d, (72, 128), f'duvar hücreleri IoU {iou_d} · boş alan IoU {iou_b}', 32, ACC, anchor='lm',
             max_w=W - 140)
        x0, y = 1300, 196
        for keys, lab in legend:
            sw = 76 // len(keys)
            for j, key in enumerate(keys):
                c = tuple(int(255 * v) for v in LEGEND[key][1])
                d.rectangle([x0 + j * sw, y, x0 + (j + 1) * sw, y + 36], fill=c)
            d.rectangle([x0, y, x0 + 76, y + 36], outline=(120, 125, 135))
            text(d, (x0 + 100, y + 18), lab, 32, TXT, anchor='lm', max_w=W - x0 - 140)
            y += 66
        y += 40
        # %.. dogruluk iddiasinin yaninda durmasi gereken not (sinif dengesizligi)
        for line in ('Çoğu hücre boş;', 'asıl ölçüt: IoU'):
            text(d, (x0, y), line, 32, ACC, max_w=W - x0 - 60)
            y += 46
        return img

    def kart_gri():
        img, d = base(gray)
        text(d, (70, 62), 'Şimdi baştan, aynı koşu: her hücre bilinmeyen' if ayni else
             'Şimdi baştan, yeni bir koşu: her hücre bilinmeyen', 52, TXT, bold=True, anchor='lm', max_w=W - 140)
        draw_robot(ImageDraw.Draw(img), pan, sx, sy, syaw, r_m=0.25)
        return img

    # bitmis harita: sure metnin kelime sayisindan; griye gecis 0,6 s (metin ayni, harita solar); gri kart
    k.cue('acilis')
    k.kart('acilis', 'bitmis harita', lambda: kart_acilis(ov_img))
    k.cue('gri')
    for i in range(n_fade - 1):
        img = kart_acilis(Image.blend(ov_img, gray, (i + 1) / n_fade))
        draw_robot(ImageDraw.Draw(img), pan, sx, sy, syaw, r_m=0.25)
        k.emit(img)
    k.kart('acilis', 'gri kopru karti', kart_gri)
    return pan


# --------------------------------------------------------------------------- 2. algoritma
def algoritma(k, kayit, cfg):
    p = cfg
    # ilk tarama: robot baslangicta dururken
    si = 0
    s = kayit.scans[si]
    ranges = kayit.scan_data[si].astype(np.float64)
    x, y, yaw = kayit.pose(s['t'])
    a_min, inc = s['angle_min'], s['angle_increment']
    rr = mask_beams(ranges, a_min, inc, p['ignore_beam_angles'])
    rr = grazing_filter(rr, a_min, inc, p['min_incidence_deg'])
    ang = a_min + inc * np.arange(rr.size)
    lim = min(s['range_max'], p['max_range'])
    res, ox, oy = p['resolution'], p['origin_x'], p['origin_y']
    scan_hz = 1.0 / np.median(np.diff(kayit.st[:50]))
    k.src('isin sayisi', s['n'], 'kayit /scan (ranges uzunlugu)')
    k.src('aci adimi', f'{math.degrees(inc):.2f} derece', 'kayit /scan angle_increment')
    k.src('tarama hizi', f'{scan_hz:.1f} Hz', 'kayit /scan zaman damgalari (ilk 50 tarama medyani)')

    def pick(target_deg, want, max_dev=12.0):
        best, bd = None, 1e9
        for i in range(rr.size):
            dev = abs((math.degrees(ang[i] + yaw) - target_deg + 180) % 360 - 180)
            ok = (np.isposinf(rr[i]) if want == 'inf' else
                  (np.isfinite(rr[i]) and s['range_min'] <= rr[i] <= lim))
            if ok and dev < bd and dev <= max_dev:
                best, bd = i, dev
        return best

    chosen = [(pick(90, 'hit'), 'hit'), (pick(-15, 'hit'), 'hit'), (pick(0, 'hit'), 'hit'),
              (pick(165, 'hit'), 'hit'), (pick(3, 'inf'), 'inf')]
    chosen = [(i, w) for i, w in chosen if i is not None]

    def cells(i):
        length = rr[i] if np.isfinite(rr[i]) else lim
        a = ang[i] + yaw
        ex, ey = x + length * math.cos(a), y + length * math.sin(a)
        c0 = (int(math.floor((x - ox) / res)), int(math.floor((y - oy) / res)))
        c1 = (int(math.floor((ex - ox) / res)), int(math.floor((ey - oy) / res)))
        return bresenham(*c0, *c1), (ex, ey)

    beams = []
    for i, w in chosen:
        cl, end = cells(i)
        beams.append({'i': i, 'kind': w, 'cells': cl, 'end': end, 'r': rr[i]})
    inf_beam = next((b for b in beams if b['kind'] == 'inf'), None)

    # bilinmeyen / sinirlama adimi: kesif baslamadan onceki son /map (robot dururken birikmis taramalar)
    t_k0 = kayit.logs[0][0] if kayit.logs else kayit.st[10]
    m_before, mi = kayit.map_at(t_k0)

    pan = Panel(0, 0, 1800, 442, -0.3, 3.55, 11.5, 6.45)
    # arka plan: ilk ustten Gazebo karesi (soluk), ayni bolge
    bg = None
    cam = kayit.cam_at(kayit.ct[0] if kayit.ct else 0)
    ci = kayit.cam_info
    if cam and ci:
        im = cv2.cvtColor(cv2.imread(cam), cv2.COLOR_BGR2RGB)
        half_w = ci['poz'][2] * math.tan(ci['hfov'] / 2)
        mpp = 2 * half_w / ci['w']
        cx0, cy0 = ci['poz'][0], ci['poz'][1]
        c0 = int((pan.x0 - (cx0 - half_w)) / mpp)
        c1 = int((pan.x1 - (cx0 - half_w)) / mpp)
        top = int(((cy0 + ci['h'] * mpp / 2) - pan.y1) / mpp)
        bot = int(((cy0 + ci['h'] * mpp / 2) - pan.y0) / mpp)
        crop = im[max(top, 0):bot, max(c0, 0):c1]
        bg = Image.fromarray(cv2.resize(crop, (pan.pw, pan.ph), interpolation=cv2.INTER_AREA))
        bg = Image.blend(Image.new('RGB', bg.size, BG), bg, 0.25)

    lf, lo = p['l_free'], p['l_occ']
    pf, po = 1 / (1 + math.exp(-lf)), 1 / (1 + math.exp(-lo))
    # adim metinleri kisa: her adim, yeni gelen kelime sayisi / OKUMA_HIZI kadar ekranda kalir (Kurgu.kart)
    steps = [
        (f'Lazer: {s["n"]} ışın, {tr(scan_hz, 0)} Hz', None),
        (f'Işının geçtiği hücreler (Bresenham): boş, L += {tr(lf, 1)}', None),
        (f'Çarptığı uç hücre: dolu, L += +{tr(lo, 2)}', None),
        (f'Dönüş yok: {tr(p["max_range"], 0)} m boş, uç dolu sayılmaz', None),
        (f'Gözlenmeyen hücre: −1 (bilinmeyen). L sınırı: [{tr(p["l_min"], 1)}; {tr(p["l_max"], 1)}]',
         'Görünen: keşif öncesi /map'),
    ]
    k.src('l_free/l_occ/l_min/l_max/max_range', f'{lf}, {lo}, {p["l_min"]}, {p["l_max"]}, {p["max_range"]}',
          'config/haritalama.yaml')
    cs = res * pan.sx

    def cell_rect(c):
        cxm, cym = ox + c[0] * res, oy + c[1] * res
        x0p, y1p = pan.w2p(cxm, cym)
        return [x0p, y1p - cs, x0p + cs, y1p]

    def grid_lines(d):
        c = (50, 54, 62)
        xs = math.ceil((pan.x0 - ox) / res)
        xe = math.floor((pan.x1 - ox) / res)
        for ci_ in range(xs, xe + 1):
            px, _ = pan.w2p(ox + ci_ * res, 0)
            d.line([px, pan.py, px, pan.py + pan.ph], fill=c, width=1)
        ys = math.ceil((pan.y0 - oy) / res)
        ye = math.floor((pan.y1 - oy) / res)
        for ri in range(ys, ye + 1):
            _, py = pan.w2p(0, oy + ri * res)
            d.line([pan.px, py, pan.px + pan.pw, py], fill=c, width=1)

    free_col = tuple(int(FREE[c] * (1 - pf) + OCC[c] * pf) for c in range(3))
    occ_col = tuple(int(FREE[c] * (1 - po) + OCC[c] * po) for c in range(3))
    PX, PY = 60, 150     # yakin plan paneli kanvasta buraya; icerik ayri goruntude cizilir (tasma kirpilir)

    def ciz(st):
        img, d = canvas()
        header(d, 'Haritalama: kendi log-odds doluluk ızgaramız')
        if st < 4:
            sub = (bg if bg is not None else Image.new('RGB', (pan.pw, pan.ph), UNK)).copy()
        else:
            sub = pan.grid_img(occ_rgb(m_before, continuous=True), (ox, oy), res)
        sd = ImageDraw.Draw(sub)
        grid_lines(sd)
        lx, ly = pan.w2p(x, y)
        if st == 0:
            for i in range(0, rr.size, 4):
                ln = rr[i] if np.isfinite(rr[i]) else (lim if np.isposinf(rr[i]) else None)
                if ln is None:
                    continue
                ex, ey = x + ln * math.cos(ang[i] + yaw), y + ln * math.sin(ang[i] + yaw)
                sd.line([lx, ly, *pan.w2p(ex, ey)], fill=(120, 60, 60), width=1)
        if 1 <= st <= 3:
            for b in beams:
                if b['kind'] == 'inf' and st < 3:
                    continue
                for c in (b['cells'][:-1] if b['kind'] == 'hit' else b['cells']):
                    sd.rectangle(cell_rect(c), fill=free_col)
            if st >= 2:
                for b in beams:
                    if b['kind'] == 'hit':
                        sd.rectangle(cell_rect(b['cells'][-1]), fill=occ_col, outline=ACC, width=2)
        if st < 4:
            for b in beams:
                if b['kind'] == 'inf' and st not in (0, 3):
                    continue
                col = (255, 80, 70) if b['kind'] == 'hit' else (90, 200, 255)
                # hucreler gorunsun diye 2.-4. adimda isin cizgisi ince
                sd.line([lx, ly, *pan.w2p(*b['end'])], fill=col, width=3 if st == 0 else 1)
            if st >= 2:
                for b in beams:
                    if b['kind'] == 'hit':
                        r0 = cell_rect(b['cells'][-1])
                        cxp, cyp = (r0[0] + r0[2]) / 2, (r0[1] + r0[3]) / 2
                        sd.ellipse([cxp - 15, cyp - 15, cxp + 15, cyp + 15], outline=ACC, width=3)
            if st == 3 and inf_beam is not None:
                # menzil disi isinin ucu: carpi (uc hucre dolu sayilmaz; yazisi adim satirinda)
                ex, ey = pan.w2p(*inf_beam['end'])
                sd.line([ex - 12, ey - 12, ex + 12, ey + 12], fill=(90, 200, 255), width=4)
                sd.line([ex - 12, ey + 12, ex + 12, ey - 12], fill=(90, 200, 255), width=4)
        draw_robot(sd, pan, x, y, yaw, r_m=0.16)
        img.paste(sub, (PX, PY))
        d = ImageDraw.Draw(img)
        d.rectangle([PX - 2, PY - 2, PX + pan.pw + 1, PY + pan.ph + 1], outline=(70, 74, 84), width=2)
        # olcek
        x_s, y_s = PX + 20, PY + pan.ph + 34
        d.line([x_s, y_s, x_s + 1.0 * pan.sx, y_s], fill=TXT, width=3)
        text(d, (x_s + pan.sx + 14, y_s), '1 m', 24, DIM, anchor='lm')
        if st == 4:
            lx2 = 760
            for col, lab in ((FREE, 'boş'), (OCC, 'dolu'), (UNK, 'bilinmeyen')):
                lx2 = swatch(d, lx2, y_s - 13, col, lab, 26, 26)
        # adim listesi: guncel adim buyuk, oncekiler soluk
        yy = 690
        for j, (main, alt) in enumerate(steps):
            if j > st:
                break
            cur = j == st
            col = TXT if cur else (110, 115, 125)
            text(d, (60, yy), f'{j + 1}.', 36 if cur else 26, ACC if cur else col, bold=True)
            text(d, (120, yy), main, 36 if cur else 26, col, bold=cur, max_w=W - 180)
            yy += 54 if cur else 40
            if cur and alt:
                text(d, (120, yy), alt, 30, DIM, max_w=W - 180)
                yy += 44
        return img

    for st in range(len(steps)):
        k.cue('adim', step=st + 1)
        k.kart('algoritma', f'adim {st + 1}', lambda st=st: ciz(st), en_az_s=2.4)


# ------------------------------------------------------------------------------- 3. kesif
def kesif(k, kayit, cfg, tol, speed_target_s, tekrar_secim=None):
    tekrar = tekrar_olayi(kayit, tekrar_secim)
    t_k0 = kayit.logs[0][0] if kayit.logs else kayit.st[0]
    t_done = kayit.done_t or kayit.ot[-1]
    # ustten kamera kesif dugumuyle hemen hemen ayni anda basladi: bolum ilk kamera karesiyle baslar
    t_a = max(t_k0 - 0.5, kayit.ct[0]) if kayit.ct else t_k0 - 0.5
    # bitis anindaki harita (kesif dugumunun kaydettigiyle ayni /map) ekranda kalsin: bir sonraki /map'ten once dur
    t_b = t_done + 0.4
    span = t_b - t_a
    speed = int(min(8, max(4, round(span / speed_target_s))))
    lay = L.load_layout(k.a.ortam)
    res, ox, oy = cfg['resolution'], cfg['origin_x'], cfg['origin_y']
    labels, vis = L.ground_truth(lay, res, origin=(ox, oy))
    goals = kayit.goal_events(tol)
    final = next((m for _, m in reversed(kayit.logs) if 'KESIF TAMAMLANDI' in m), '')
    saved = next((t for t, m in kayit.logs if 'harita kaydedildi' in m and m.startswith('harita kaydedildi')), None)
    k.src('hiz carpani', f'{speed}x', f'kesif {span:.1f} s (sim) / hedef ~{speed_target_s} s video')
    k.src('ulasilan hedef (ekranda sayac)', len(goals),
          f'kayit: robotun /kesif/yol son noktasina {tol} m yaklasma anlari; kesif logu: "{final}"')
    cov_cache = {}

    def coverage(mi):
        if mi not in cov_cache:
            data = np.load(os.path.join(kayit.raw, 'maps', kayit.maps[mi][1]))
            cov_cache[mi] = compare(data, labels, vis, res)['kapsama']
        return cov_cache[mi]

    pl = Panel(40, 150, 900, 675, -1.0, -1.0, 15.0, 11.0)
    pr = Panel(980, 150, 900, 675, -1.0, -1.0, 15.0, 11.0)
    ci = kayit.cam_info
    k.cue('lazer_bas')
    n_frames = int(span * FPS / speed)
    gi = 0
    cam_cache = {}
    last_goal_txt = ''
    note_frames = int(FPS * 7)
    done_cued = False
    final_img = None
    for f_i in range(n_frames + 1):
        t = t_a + f_i * speed / FPS
        while gi < len(goals) and goals[gi][0] <= t:
            k.cue('hedef')
            gi += 1
        if not done_cued and t >= t_done:
            k.cue('lazer_son')
            k.cue('kayit')
            done_cued = True
        img, d = canvas()
        x, y, yaw = kayit.pose(t)
        # sol: ustten Gazebo
        cp = kayit.cam_at(t)
        if cp:
            if cp not in cam_cache:
                cam_cache.clear()
                im = cv2.cvtColor(cv2.imread(cp), cv2.COLOR_BGR2RGB)
                cam_cache[cp] = Image.fromarray(cv2.resize(im, (pl.pw, pl.ph), interpolation=cv2.INTER_AREA))
            img.paste(cam_cache[cp], (pl.px, pl.py))
        d = ImageDraw.Draw(img)
        cx_, cy_ = pl.w2p(x, y)
        d.ellipse([cx_ - 22, cy_ - 22, cx_ + 22, cy_ + 22], outline=ROBOT, width=3)
        # sag: /map
        data, mi = kayit.map_at(t)
        if data is not None:
            img.paste(pr.grid_img(occ_rgb(data), (ox, oy), res), (pr.px, pr.py))
        d = ImageDraw.Draw(img)
        j = int(np.searchsorted(kayit.ot, t, side='right'))
        tr_pts = kayit.oxy[:j:10]
        if len(tr_pts) > 1:
            d.line([pr.w2p(*q) for q in tr_pts] + [pr.w2p(x, y)], fill=TRAIL, width=3)
        path = kayit.path_at(t) if t < t_done else None
        if path:
            pts = [pr.w2p(*q) for q in path]
            for q0, q1 in zip(pts[::2], pts[1::2]):
                d.line([q0, q1], fill=GOAL, width=2)
            draw_goal(d, pr, path[-1])
        show_retry = tekrar is not None and tekrar[0] <= t < tekrar[0] + RETRY_S * speed
        if show_retry:
            # temizlenmeyen sinir kumesi (kesikli halka) ve yeni bakis noktasi (dolu halka), aralarinda cizgi
            kx, ky = pr.w2p(*tekrar[1]['kume'])
            bx, by = pr.w2p(*tekrar[1]['bakis'])
            for a0 in range(0, 360, 30):
                d.arc([kx - 30, ky - 30, kx + 30, ky + 30], a0, a0 + 18, fill=RETRY, width=5)
            d.line([kx, ky, bx, by], fill=RETRY, width=3)
            d.ellipse([bx - 16, by - 16, bx + 16, by + 16], outline=RETRY, width=5)
        draw_robot(d, pr, x, y, yaw, r_m=0.22)
        for pan in (pl, pr):
            d.rectangle([pan.px - 2, pan.py - 2, pan.px + pan.pw + 1, pan.py + pan.ph + 1],
                        outline=(70, 74, 84), width=2)
        text(d, (pl.px, pl.py + pl.ph + 26), 'Gazebo, üstten (sunucu kipinde eklenen geçici kamera)', 22, DIM,
             anchor='lm', max_w=pl.pw)
        text(d, (pr.px, pr.py + pr.ph + 26), '/map: kendi log-odds ızgaramız (0,05 m), canlı', 22, DIM,
             anchor='lm', max_w=pr.pw)
        # ust serit
        d.rectangle([0, 0, W, 112], fill=PANEL)
        text(d, (40, 36), 'Otomatik keşif ile haritalama', 32, TXT, bold=True, anchor='lm')
        cov = coverage(mi) if mi is not None else 0.0
        stats = (f'Simülasyon zamanı {tr(t, 1)} s   ·   Kat edilen yol {tr(kayit.dist(t), 1)} m   ·   '
                 f'Kapsama %{tr(100 * cov, 1)}   ·   Ulaşılan hedef {gi}')
        text(d, (40, 84), stats, 28, TXT, anchor='lm', max_w=W - 300)
        tag = f'{speed}× hız'
        f = font(34, True)
        tw = d.textlength(tag, font=f)
        d.rounded_rectangle([W - 60 - tw - 30, 30, W - 40, 82], radius=10, fill=ACC)
        d.text((W - 40 - 15 - tw, 56), tag, font=f, fill=BG, anchor='lm')
        # alt bolum: lejant + olay
        yb = 885
        xx = 40
        xx = swatch(d, xx, yb, FREE, 'boş', 24, 24)
        xx = swatch(d, xx, yb, OCC, 'dolu', 24, 24, outline=(150, 150, 150))
        xx = swatch(d, xx, yb, UNK, 'bilinmeyen', 24, 24)
        xx = swatch(d, xx, yb, ROBOT, 'robot', 24, 24, shape='circle')
        xx = swatch(d, xx, yb, TRAIL, 'robotun yolu (/odom)', 24, 24, shape='line')
        xx = swatch(d, xx, yb, GOAL, 'keşif hedefi: seçilen sınır ve planlanan yol', 24, 24, shape='ring')
        # olay satiri
        new_goal = [m for tt, m in kayit.logs if tt <= t and m.startswith('yeni hedef')]
        # kesif dugumunun uyarisi (ilerleme yok -> kara liste) ~2,5 s video ekranda kalsin
        warn = [m for tt, m in kayit.logs if tt <= t < tt + 2.5 * speed and 'ilerleme yok' in m]
        mw = re.search(r'\(([-\d.]+), ([-\d.]+)\)', warn[-1]) if warn else None
        if t >= t_done:
            ev = 'KEŞİF TAMAMLANDI: ulaşılabilir sınır kalmadı · harita kaydedildi (.pgm + .yaml)'
            col = ACC
        elif show_retry:
            e = tekrar[1]
            ev = (f'Engel arkasındaki sınır temizlenmedi → başka bakış noktasından tekrar (deneme {e["deneme"]}/'
                  f'{e["en_fazla"]}): kesikli halka sınır, dolu halka yeni bakış noktası')
            col = RETRY
        elif mw:
            ev = (f'Keşif uyarısı: hedefe ilerleme yok → kara liste (x {tr(float(mw.group(1)), 2)} m, '
                  f'y {tr(float(mw.group(2)), 2)} m); robot geri çekilip yeni sınır seçiyor')
            col = ACC
        elif new_goal:
            mm = re.match(r'yeni hedef \(([-\d.]+), ([-\d.]+)\), yol ([\d.]+) m', new_goal[-1])
            ev = (f'Yeni hedef (boş-bilinmeyen sınır kümesi): x {tr(float(mm.group(1)), 2)} m, '
                  f'y {tr(float(mm.group(2)), 2)} m · Dijkstra yolu {tr(float(mm.group(3)), 2)} m') if mm else ''
            col = TXT
        else:
            ev, col = 'Keşif başlıyor: robot /map\'teki boş-bilinmeyen sınırlarına gidiyor', TXT
        text(d, (40, 960), ev, 28, col, bold=t >= t_done or show_retry, anchor='lm', max_w=W - 80)
        if f_i < note_frames:
            msg = 'Gezinim: keşif algoritması (bonus). Elle sürüş: teleop_twist_keyboard'
            f2 = font(28, True)
            tw = d.textlength(msg, font=f2)
            d.rounded_rectangle([40, 1005, 40 + tw + 40, 1057], radius=10, fill=(45, 50, 62), outline=ACC, width=2)
            d.text((60, 1031), msg, font=f2, fill=TXT, anchor='lm')
        k.emit(img)
        final_img = img
        last_goal_txt = ev
        t_shown = t
    # bitis karesi biraz beklesin
    k.emit(final_img, repeat=int(FPS * 2.0))
    run = {'sure_kesif': None, 'yol_kesif': None, 'hedef_kesif': None}
    m = re.search(r'sure (\d+) s \(sim\), yol ([\d.]+) m, ulasilan hedef (\d+)', final)
    if m:
        run = {'sure_kesif': int(m.group(1)), 'yol_kesif': float(m.group(2)), 'hedef_kesif': int(m.group(3))}
    if tekrar is not None:
        k.src('yeniden deneme etiketi', f'sim {tekrar[0]:.1f} s: {tekrar[1]["satir"]}',
              'kesif dugumu /rosout' + (f' (--tekrar_kume {tekrar_secim})' if tekrar_secim else
                                        ' (sonrasinda ayni kume icin deneme / vazgecme olmayan kucuk kume)'))
    # tekil (kume, bakis) ciftleri: ayni yeniden deneme hedefi (hedef degisip geri donunce) iki kez secilebilir
    run['tekrar_sayisi'] = len({RETRY_RE.search(m).groups()[2:] for _, m in kayit.logs if RETRY_RE.search(m)})
    run['vazgecilen'] = sum(1 for _, m in kayit.logs if GIVEUP_RE.search(m))
    warns = [(tt, m) for tt, m in kayit.logs if 'ilerleme yok' in m]
    k.src('kesif uyarisi (olay satiri)', [f'sim {tt:.1f} s: {m}' for tt, m in warns], 'kesif dugumu /rosout')
    k.src('son ekrandaki simulasyon zamani', f'{t_shown:.1f} s', 'kayit /odom; kesif bolumunun son karesi')
    run.update(speed=speed, goals_detected=len(goals), t_done=t_done, t_k0=t_k0, t_shown=t_shown,
               uyarilar=warns,
               yol_odom=kayit.dist(t_done), saved_log=saved, final_log=final,
               kapsama_son=coverage(kayit.map_at(t_done)[1]))
    return run


# ---------------------------------------------------------------------------- 4. parametre
def parametre(k, son, rk):
    rows = read_csv_all(os.path.join(son, 'soru2_param_metrikler.csv'))
    keys = ('R005', 'R010', 'R020')
    pw, ph = 580, 435

    def ciz():
        img, d = canvas()
        header(d, 'Parametre: hücre boyu (aynı kayıt)')
        xr = []
        for j, key in enumerate(keys):
            data, meta = load_map(os.path.join(son, 'soru2_param_haritalar', f'harita_{key}.yaml'))
            res = float(meta['resolution'])
            org = meta['_origin'][:2]
            pan = Panel(40 + j * (pw + 40), 200, pw, ph, -0.5, -0.5, 14.5, 10.75)
            img.paste(pan.grid_img(occ_rgb(data), org, res), (pan.px, pan.py))
            d = ImageDraw.Draw(img)
            d.rectangle([pan.px - 2, pan.py - 2, pan.px + pw + 1, pan.py + ph + 1], outline=(70, 74, 84), width=2)
            lab = f'{tr(rows[key]["cozunurluk_m"], 2)} m' + (' (varsayılan)' if j == 0 else '')
            text(d, (pan.px + pw / 2, 152), lab, 38, ACC if j == 0 else TXT, bold=True, anchor='mm', max_w=pw)
            xr.append(pan.px + pw - 14)
        # tek tablo: satir adi solda bir kez, degerler her haritanin altinda
        yy = 730
        for lab, col in (('Duvar IoU', 'dolu_iou'), ('Boş alan IoU', 'bos_iou')):
            d.rectangle([40, yy - 44, W - 40, yy + 44], fill=PANEL)
            text(d, (60, yy), lab, 36, TXT, anchor='lm')
            for key, x in zip(keys, xr):
                text(d, (x, yy), tr(rows[key][col], 3), 46, TXT, bold=True, anchor='rm')
            yy += 110
        return img

    for key in keys:
        k.src(f'param {key}', {n: rows[key][n] for n in ('cozunurluk_m', 'dolu_iou', 'bos_iou')},
              'soru2_param_metrikler.csv')
    k.cue('adim', step='param')
    k.kart('parametre', 'parametre karti', ciz)


# ------------------------------------------------------------------------------- 5. sonuc
def sonuc(k, son, kosu, run, rk, ayni):
    csv_row = read_csv_row(os.path.join(son, 'soru2_kesif_metrikler.csv'), 'ayar', 'soru2_harita.yaml')
    # tablo tam hassasiyetli yeniden hesaptan (csv 4 basamaga yuvarli); yeniden hesap csv ile ayni olmali
    *_, row = evaluate_file(os.path.join(son, 'soru2_harita.yaml'), k.a.ortam)
    for kk, v in csv_row.items():
        if isinstance(v, float) and kk in row and not math.isnan(v) and abs(row[kk] - v) > 5e-5 * max(1, abs(v)):
            raise SystemExit(f'{kk}: yeniden hesap {row[kk]}, csv {v}')
    data, meta = load_map(os.path.join(son, 'soru2_harita.yaml'))
    g = run.get('golge')
    # komutla surulen tur (soru2_elle_*, kesif kapali, ayri kosu): varsa duvar IoU sonuc kartina yazilir
    elle_csv = os.path.join(son, 'soru2_elle_metrikler.csv')
    elle = read_csv_row(elle_csv, 'ayar', 'soru2_elle_harita.yaml') if os.path.exists(elle_csv) else None
    elle_satir = (f'Keşif kapalı, komutla sürülen turda duvar IoU: {tr(elle["dolu_iou"], 3)}' if elle
                  else 'Elle sürüş haritası henüz yok.')
    if elle:
        k.src('komutla surulen tur', {'dolu_iou': elle['dolu_iou']}, 'soru2_elle_metrikler.csv')

    def ciz():
        img, d = canvas()
        header(d, 'Sonuç: harita kaydı ve karşılaştırma')
        # sol: kaydedilen harita
        pan = Panel(40, 150, 900, 660, -0.5, -0.5, 14.5, 10.5)
        img.paste(pan.grid_img(occ_rgb(data), meta['_origin'][:2], float(meta['resolution'])), (pan.px, pan.py))
        d = ImageDraw.Draw(img)
        d.rectangle([pan.px - 2, pan.py - 2, pan.px + pan.pw + 1, pan.py + pan.ph + 1], outline=(70, 74, 84), width=2)
        text(d, (40, 850), 'soru2_harita.pgm + .yaml (nav2 biçimi)', 34, ACC, bold=True, max_w=900)
        # sag: gercek plana gore iki sayi (duvar ve bos alan IoU acilista), kosu ozeti, sinirlar
        x0 = 1000
        # 4 basamak: csv ile ayni (precision 3 basamakta 1,000'e yaklasir; kapsama 0.9977)
        tab = [('Duvar precision / recall', f'{tr(row["dolu_precision"], 4)} / {tr(row["dolu_recall"], 4)}'),
               ('Kapsama', tr(row['kapsama'], 4))]
        yy = 200
        for lab, val in tab:
            d.rectangle([x0, yy - 34, W - 40, yy + 86], fill=PANEL)
            text(d, (x0 + 20, yy), lab, 32, DIM, anchor='lm', max_w=W - x0 - 80)
            text(d, (x0 + 20, yy + 48), val, 44, TXT, bold=True, anchor='lm')
            yy += 140
        yy += 10
        if ayni:
            lines = [f'Keşif: {rk["sure"]:.0f} s, {tr(rk["yol"], 1)} m, {rk["hedef"]} hedef']
        else:
            lines = [f'Rapor koşusu {rk["ad"]}: {rk["sure"]:.0f} s, {tr(rk["yol"], 1)} m, {rk["hedef"]} hedef']
            if run.get('sure_kesif') is not None:
                lines.append(f'Bu videodaki koşu: {run["sure_kesif"]} s, {tr(run["yol_kesif"], 1)} m, '
                             f'{run["hedef_kesif"]} hedef')
        if g:
            # yansiz ifade: bu hucreler golge olmak zorunda degil (gozlenip ara degerde kalmis da olabilir)
            lines.append(f'Bilinmeyen kalan boş hücre: {g["bu"]}')
            if g.get('k5') is not None:
                # izleyen icin "onceki kosu" diye bir sey yok: neyin farkli yapildigi yazilir (k5: yeniden deneme yok)
                lines.append(f'Başka bakış noktasından yeniden deneme olmadan: {g["k5"]}')
        for line in lines:
            text(d, (x0, yy), line, 34, TXT, max_w=W - x0 - 40)
            yy += 62
        yy += 30
        for line in ('Poz: gürültüsüz odometri.', elle_satir):
            text(d, (x0, yy), line, 32, DIM, max_w=W - x0 - 40)
            yy += 54
        return img

    k.src('sonuc tablosu', {kk: row[kk] for kk in ('dolu_precision', 'dolu_recall', 'kapsama')},
          'soru2_kesif_metrikler.csv (soru2_harita.yaml satiri)')
    k.src('rapor kosusu', rk, 'soru2_kesif_ozeti.md')
    k.cue('sonuc')
    k.kart('sonuc', 'sonuc karti', ciz)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--raw', default='~/rk6_q2_video_raw')
    ap.add_argument('--kosu', default='~/rk6_q2_video')
    ap.add_argument('--out', default='~/rk6_q2_video')
    ap.add_argument('--sonuc', default=results_dir())
    ap.add_argument('--ortam', default=default_layout())
    ap.add_argument('--harita_parametreleri', default=os.path.join(package_root(), 'config', 'haritalama.yaml'))
    ap.add_argument('--kesif_parametreleri', default=os.path.join(package_root(), 'config', 'kesif.yaml'))
    ap.add_argument('--kesif_video_s', type=float, default=57.0, help='kesif bolumunun hedef suresi (video s)')
    ap.add_argument('--bolum', default='12345', help='uretilecek bolumler (deneme icin)')
    ap.add_argument('--tekrar_kume', default=None,
                    help='videoda etiketlenecek yeniden denemenin kume merkezi "x,y" (bos: otomatik secim)')
    a = ap.parse_args(argv)
    raw, kosu, son = (os.path.expanduser(v) for v in (a.raw, a.kosu, a.sonuc))
    with open(a.harita_parametreleri, encoding='utf-8') as f:
        cfg = yaml.safe_load(f)['haritalama']['ros__parameters']
    with open(a.kesif_parametreleri, encoding='utf-8') as f:
        kcfg = yaml.safe_load(f)['kesif']['ros__parameters']
    kayit = Kayit(raw)
    print(f'kayit: {len(kayit.maps)} harita, {len(kayit.scans)} tarama, {len(kayit.odom)} odom, '
          f'{len(kayit.cams)} ustten kare, {len(kayit.paths)} yol, bitti {kayit.done_t}')
    k = Kurgu(a)
    run = {}
    rk = rapor_kosusu(os.path.join(son, 'soru2_kesif_ozeti.md'))
    ayni = ayni_kosu(rk, kayit_bitis(kayit))
    print(f'rapor kosusu {rk}; bu video kosusuyla ayni: {ayni}')
    if '1' in a.bolum:
        acilis(k, son, kayit, cfg, rk, ayni)
    print(f'acilis: {k.n} kare')
    if '2' in a.bolum:
        algoritma(k, kayit, cfg)
    print(f'algoritma: {k.n} kare')
    if '3' in a.bolum:
        sec = tuple(float(v) for v in a.tekrar_kume.split(',')) if a.tekrar_kume else None
        run = kesif(k, kayit, cfg, kcfg['hedef_toleransi'], a.kesif_video_s, sec)
    print(f'kesif: {k.n} kare; {run}')
    # kesif dugumunun bitis aninda kaydettigi harita (videodaki son /map ile ayni an)
    hy = os.path.join(kosu, 'kesif_sonu_harita.yaml')
    if os.path.exists(hy):
        *_, ev = evaluate_file(hy, a.ortam)
        run['eval'] = ev
        k.src('bu kosu haritasi', {kk: ev[kk] for kk in ('dogruluk', 'dolu_iou', 'bos_iou', 'kapsama')},
              f'evaluate_file({hy})')
    # haritada bilinmeyen kalan gercek bos hucreler: rapor haritasi ve (varsa) rapor/sonuclar/soru2_k5/ altinda
    # arsivlenen onceki rapor kosusu k5
    lay = L.load_layout(a.ortam)
    golge = {}
    for key, fn in (('bu', 'soru2_harita.yaml'), ('k5', os.path.join('soru2_k5', 'soru2_harita.yaml'))):
        fp = os.path.join(son, fn)
        if os.path.exists(fp):
            data_, labels_, _v, res_, org_, _r = evaluate_file(fp, a.ortam)
            golge[key] = golge_sayilari(data_, labels_, lay, res_, org_)[0]
    if golge:
        run['golge'] = golge
        k.src('haritada bilinmeyen kalan gercek bos hucre', golge,
              'evaluate.golge_sayilari (soru2_harita / soru2_k5/soru2_harita)')
    if '4' in a.bolum:
        parametre(k, son, rk)
    if '5' in a.bolum:
        sonuc(k, son, kosu, run, rk, ayni)
    with open(os.path.join(k.out, 'cues.json'), 'w', encoding='utf-8') as f:
        json.dump({'duration': k.n / FPS, 'cues': k.cues}, f, ensure_ascii=False, indent=1)
    run_out = {kk: v for kk, v in run.items() if kk != 'eval'}
    if 'eval' in run:
        run_out['eval'] = {kk: run['eval'][kk] for kk in ('dogruluk', 'dolu_iou', 'bos_iou', 'kapsama',
                                                         'dengeli_dogruluk', 'bilinen_hucre')}
    with open(os.path.join(k.out, 'kaynaklar.json'), 'w', encoding='utf-8') as f:
        json.dump({'kaynaklar': k.sources, 'kosu': run_out, 'okuma_siniri_kelime_s': OKUMA_HIZI,
                   'okuma': k.okuma}, f, ensure_ascii=False, indent=1, default=str)
    print(f'{k.n} kare ({k.n / FPS:.1f} s) -> {k.fdir}; {len(k.cues)} ses isareti; kaynaklar.json')
    print('okuma hizi (sabit kart adimlari; kesif bolumu sayilmaz):')
    for o in k.okuma:
        print(f"  {o['bolum']:10s} {o['adim']:18s} t0 {o['t0']:7.2f} s  {o['kelime']:3d} kelime / "
              f"{o['sure_s']:5.2f} s = {o['kelime_s']:.2f} kelime/s")


if __name__ == '__main__':
    main()
