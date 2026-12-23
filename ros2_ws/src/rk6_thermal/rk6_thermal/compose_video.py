#!/usr/bin/env python3
"""compose_video: demo_recorder'in ham kaydini 1920x1080, 30 fps video karelerine cevirir
(<out>/frames/%06d.jpg) ve ses isaretlerini yazar (<out>/cues.json; mix_audio okur). Kodlama (H.264)
ffmpeg ile ayrica yapilir (video/KURGU-NOTU.md).

Soru 1 demo videosu (2026-12-13; 8 kup, sanal sensor node'u, 12 durumlu durum makinesi):
  1. Acilis (A, gercek hiz, ~4-5 s): parmaklar en sicak kupe (yerlesim_1: ocak, 85 C) degiyor,
     robot COK SICAK uyarisi verip elini cekiyor. Yazi: "5 yerlesim - 40 kup - 40 dogru"
     (rapor/sonuclar/soru1_ozet.md'den okunur). Tablo yalniz bu kupu gosterir.
  2. Aciklama kartlari (sure kelime sayisindan hesaplanir, asagida "Okuma hizi"):
     (a) sensor, 3 adim: temas 1,5 mm / yakin alan 20 mm / otesi nesne yok bantlari ve kayittaki
     ocak dokunusunun egrisi (karardan 7 s sonrasina kadar: okumanin oda sicakligina donusu gorunur);
     ortama donus (tau_ortam); ADC Gauss gurultusu sigma 0,5 LSB + karar ortalamasi.
     (b) durum makinesi diyagrami (state_machine.GECISLER), ocak kupunun yolu adim adim (5 adim) +
     GECERSIZ yolu (--invalid-run: rapordaki bos hedef testi).
  3. Tam tur (--speed kat, varsayilan 3x; ekranda yazar): canli sicaklik, GECERLI/GECERSIZ +
     status, aktif durum (mini diyagram), karar, /thermal/warning mesajlari, tepki etiketleri.
  4. Sonuc: once bu kaydin kendi sonucu (soru1_kosu_video.json), sonra degerlendirme kosularinin
     ozeti (soru1_ozet.md: yerlesim, kup, dogru sayisi, oran, ortalama gorev suresi).

Okuma hizi: her sabit kart adimi, o adimda ILK KEZ gorunen kelime sayisi x 10 + 1 kare (30 fps)
ekranda kalir; yani en cok 3 kelime/s (en az ADIM_MIN_S). Sayim kurali (kelime_say): boslukla ayrilan,
icinde harf ya da rakam olan her parca bir kelime (sayi ve birim ayri sayilir; yalniz isaretten
olusan parcalar sayilmaz). Sayilan: basliklar, bant etiketleri, maddeler, grafik basligi ve karar
etiketi, diyagramda O ADIMDA VURGULANAN kutu (ad + aciklama) ve ok etiketleri, alt yazi, sonuc
sayilari. Sayilmayan: onceki adimdan kalan (soluk basilan) yazi, diyagramin vurgusuz (soluk) kutu
ve ok etiketleri, grafik eksen sayilari, sonuc kartinin alt kunye satiri. Sayim elle tutulmaz:
Kart.yaz ile basilan yazidan cikar; tablo calisma sonunda yazilir ve <out>/okuma.json'a kaydedilir.
Acilis ve tam tur hareketli goruntudur, bu olcutun disindadir.

Toplam sure: --max-total (varsayilan 115 s) asilacaksa tur hizi 0,1 adimlarla yukseltilir (ekrandaki
"N× hız" etiketi gercek degeri yazar) ve UYARI basilir; --max-total 0 bu korumayi kapatir.

Ekrandaki tum yazilar Turkce karakterlidir; koddaki ASCII adlar (durum, status, uyari metni)
dogrudan basilmaz, asagidaki tablolarla cevrilir.

Kullanim:
  ros2 run rk6_thermal compose_video --raw ~/rk6_video_raw_soru1 --out ~/rk6_video_soru1 \
      --results ~/rk6_video_soru1_results/soru1_kosu_video.json --summary <rapor/sonuclar/soru1_ozet.md> \
      --invalid-run <rapor/sonuclar/soru1_gecersiz_testi.json>
  --cards-only: yalniz kartlari <out>/kartlar/*.png olarak yazar ve okuma tablosunu basar (frames/ ve
      cues.json'a dokunmaz; tasma ve okuma hizi denetimi icin).
"""
import argparse
import bisect
import glob
import json
import os
import re
import shutil

import cv2
import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

from rk6_thermal.levels import classify
from rk6_thermal.state_machine import GECISLER
from rk6_thermal.thermal_model import ThermalParams

W, H, FPS = 1920, 1080, 30
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

NAMES = {'buz': 'Buz', 'dondurma': 'Dondurma', 'icecek': 'İçecek', 'su': 'Su', 'oda': 'Oda',
         'kahve': 'Kahve', 'corba': 'Çorba', 'ocak': 'Ocak', 'sinir': 'Sınır'}
LEVEL_TR = ['ÇOK SOĞUK', 'SOĞUK', 'ILIK', 'SICAK', 'ÇOK SICAK']
LEVEL_RGB = [(120, 200, 255), (40, 120, 235), (110, 190, 110), (255, 150, 40), (235, 45, 35)]
ZONE_TR = {'soguk': 'soğuk', 'normal': 'normal', 'sicak': 'sıcak'}
# durum makinesi (ASCII enum degeri -> ekrandaki ad)
STATE_TR = {'BASLA': 'BAŞLA', 'SEC': 'SEÇ', 'YAKLAS': 'YAKLAŞ', 'DOKUN_OLC': 'DOKUN-ÖLÇ',
            'GECERSIZ': 'GEÇERSİZ', 'SINIFLANDIR': 'SINIFLANDIR', 'TEPKI_TASI': 'TEPKİ: TAŞI',
            'TEPKI_SOGUK_UYARI': 'TEPKİ: SOĞUK UYARI', 'TEPKI_SICAK_UYARI': 'TEPKİ: SICAK UYARI',
            'HATA': 'HATA', 'EVE_DON': 'EVE DÖN', 'BITTI': 'BİTTİ'}
STATE_SHORT = dict(STATE_TR, TEPKI_SOGUK_UYARI='TEPKİ: SOĞUK', TEPKI_SICAK_UYARI='TEPKİ: SICAK')
STATE_DESC = {'BASLA': 'kontrolcüler bekleniyor', 'SEC': 'sıradaki küp', 'YAKLAS': 'yanına in, dokunmadan',
              'DOKUN_OLC': 'kapan, geçerli örnek topla', 'GECERSIZ': 'geçerli örnek yok',
              'SINIFLANDIR': 'düzeltme + eşikler', 'TEPKI_TASI': 'kendi bölgesine taşı',
              'TEPKI_SOGUK_UYARI': 'bırak, uyarı: ekranda sağ', 'TEPKI_SICAK_UYARI': 'çekil, uyarı: ekranda sol',
              'HATA': 'hareket hatasında bırak', 'EVE_DON': 'başlangıç pozu', 'BITTI': 'sonuçlar yazıldı'}
EVENT_TR = {'hazir': 'hazır', 'hazir_degil': 'hazır değil', 'nesne_var': 'nesne var',
            'nesne_kalmadi': 'nesne kalmadı', 'yaklasildi': 'yaklaşıldı', 'olcum_gecerli': 'ölçüm geçerli',
            'olcum_gecersiz': 'ölçüm geçersiz', 'tekrar_dene': 'tekrar dene', 'atla': 'atla',
            'evde': 'evde', 'tepki_bitti': 'tepki bitti'}
STATUS_TR = {'TEMAS': 'TEMAS', 'YAKIN_ALAN': 'YAKIN ALAN', 'NESNE_YOK': 'NESNE YOK', 'SENSOR_YOK': 'SENSÖR YOK'}
BG = (17, 19, 24)
PANEL = (28, 31, 38)
TXT = (235, 237, 240)
DIM = (150, 155, 165)
HI = (255, 170, 60)
OK_G = (120, 220, 140)
BAD = (230, 80, 70)


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


F = {k: font(*v) for k, v in {
    'cap': (32, True), 'small': (19, False), 'small_b': (19, True), 'tab': (22, False),
    'tab_b': (22, True), 'big': (92, True), 'lvl': (40, True), 'hook': (64, True), 'hook_s': (52, True),
    'title': (50, True), 'mid': (28, False), 'mid_b': (28, True), 'tag': (28, True),
    'row': (20, False), 'row_b': (20, True), 'chip': (17, True), 'sm_b': (19, True), 'sm_d': (16, False),
    'mini': (14, True), 'lab': (15, False), 'body': (23, False), 'body_b': (23, True),
    'warn': (30, True), 'react': (27, True),
    # sabit kartlar (az yazi, buyuk punto)
    'kart': (32, False), 'kart_b': (34, True), 'band': (25, True), 'band_s': (21, True),
    'smn': (22, True), 'smd': (18, False), 'smlab': (17, False), 'sonuc': (64, True),
    'stat': (120, True), 'stat_l': (34, False)}.items()}

# ---------------------------------------------------------------- okuma hizi (sabit kartlar)
OKUMA_KELIME_S = 3.0        # bir kart adiminda en cok kelime/s
ADIM_MIN_S = 2.0            # en kisa kart adimi [s]
NBSP = ' '             # bolunmez bosluk: wrap() yalniz ' ' karakterinden boler


def kelime_say(text):
    """Okuma sayimi: boslukla (bolunmez bosluk dahil) ayrilan, icinde harf ya da rakam olan her parca."""
    return sum(1 for w in str(text).split() if any(ch.isalnum() for ch in w))


def adim_kare(kelime):
    """Kart adiminin kare sayisi: kelime x 10 + 1 kare (30 fps) = 3 kelime/s'nin hemen alti."""
    return max(int(round(kelime * FPS / OKUMA_KELIME_S)) + 1, int(round(FPS * ADIM_MIN_S)))


class Kart:
    """Sabit kart: resim + o adimda ILK KEZ gorunen yazilarin listesi (okuma sayimi buradan cikar).
    yaz(..., yeni=True) ile basilan yazi sayilir; onceki adimdan kalan yazi yeni=False ve soluk
    renkle basilir. Yazi sag sinirdan (sag) tasarsa UYARI basilir."""

    def __init__(self, ad=''):
        self.ad = ad
        self.img = Image.new('RGB', (W, H), BG)
        self.d = ImageDraw.Draw(self.img)
        self.okunan = []

    def yaz(self, xy, text, f, fill, yeni=True, sag=W - 40):
        self.d.text(xy, text, font=f, fill=fill)
        x1 = xy[0] + self.d.textlength(text, font=f)
        if x1 > sag + 0.5 or xy[0] < 0 or xy[1] + f.size > H:
            print(f'UYARI: kart yazisi tasiyor ({self.ad}): "{text}" x={xy[0]:.0f}..{x1:.0f} (sinir {sag:.0f})')
        if yeni:
            self.okunan.append(text)

    def say(self, text):
        """d.text disinda basilan (cip, diyagram) yeni yaziyi sayima ekle."""
        self.okunan.append(text)

    @property
    def kelime(self):
        return sum(kelime_say(t) for t in self.okunan)


def c1(v, nd=1):
    """Ondalik virgullu sayi."""
    return f'{v:.{nd}f}'.replace('.', ',')


def name_of(o):
    return NAMES.get(o, (o or '').capitalize())


# ---------------------------------------------------------------- veri
def load(raw):
    over = sorted(glob.glob(os.path.join(raw, 'overview', '*.jpg')))
    wrist = sorted(glob.glob(os.path.join(raw, 'wrist', '*.jpg')))
    o_t = [int(os.path.basename(p)[:-4]) * 1e-9 for p in over]
    w_t = [int(os.path.basename(p)[:-4]) * 1e-9 for p in wrist]
    rec = {k: [] for k in ('temp', 'tip', 'chain', 'event', 'state', 'warning', 'valid')}
    with open(os.path.join(raw, 'log.jsonl'), encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            rec.setdefault(r['kind'], []).append(r)
    for lst in rec.values():
        lst.sort(key=lambda r: r['t'])
    return over, o_t, wrist, w_t, rec


class Timeline:
    def __init__(self, rec, cfg):
        self.cfg = cfg
        self.temps = rec['temp']
        self.tt = [r['t'] for r in self.temps]
        self.tips = rec['tip']
        self.pt = [r['t'] for r in self.tips]
        # kup olaylari: thermal_pick'in 'state' / 'warning' kopyalari ayri listelerde
        self.events = [e for e in rec['event'] if e.get('type') not in ('state', 'warning')]
        self.et = [e['t'] for e in self.events]
        self.states = rec['state'] or [dict(t=e['t'], state=e['state'], obj=e.get('obj'))
                                       for e in rec['event'] if e.get('type') == 'state']
        self.st = [s['t'] for s in self.states]
        self.warnings = rec['warning']
        start = next((e for e in self.events if e['type'] == 'start'), {})
        self.edges = start.get('edges', [0.0, 15.0, 30.0, 50.0])
        # buyuk sicaklik yazisi: kayittaki en genis deger GECERLI rozetine degmesin (tek boyut, titremesiz)
        vals = [r['value'] for r in self.temps] or [0.0]
        cands = [f'{c1(min(vals))} °C', f'{c1(max(vals))} °C']
        size = 92
        while max(font(size, True).getlength(c) for c in cands) > 392 and size > 60:
            size -= 2
        self.big = font(size, True)
        self.objs = []
        for e in self.events:
            o = e.get('obj')
            if o and o not in self.objs:
                self.objs.append(o)

    def _at(self, ts, lst, t):
        i = bisect.bisect_right(ts, t) - 1
        return None if i < 0 else lst[i]

    def temp(self, t):
        return self._at(self.tt, self.temps, t)

    def tip(self, t):
        return self._at(self.pt, self.tips, t)

    def state(self, t):
        s = self._at(self.st, self.states, t)
        return s['state'] if s else None

    def transition(self, t):
        """(onceki, simdiki) durum: diyagramda son gecis okunu vurgulamak icin."""
        i = bisect.bisect_right(self.st, t) - 1
        if i < 1:
            return None
        return self.states[i - 1]['state'], self.states[i]['state']

    def upto(self, t):
        return self.events[:bisect.bisect_right(self.et, t)]

    def current_obj(self, t):
        evs = self.upto(t)
        for e in reversed(evs):
            if e['type'] in ('home', 'end'):
                return None
            if e.get('obj'):
                return e['obj']
        return None

    def decision(self, obj, t=None):
        for e in self.events:
            if e['type'] == 'decision' and e.get('obj') == obj and (t is None or e['t'] <= t):
                return e
        return None

    def history(self, t, span):
        i0 = bisect.bisect_left(self.tt, t - span)
        i1 = bisect.bisect_right(self.tt, t)
        return self.temps[i0:i1]

    def tips_between(self, t0, t1):
        i0 = bisect.bisect_left(self.pt, t0)
        i1 = bisect.bisect_right(self.pt, t1)
        return self.tips[i0:i1]

    def caption(self, t):
        evs = self.upto(t)
        if not evs:
            return 'Hazırlanıyor: oda sıcaklığı temassız ölçülüyor'
        e = evs[-1]
        k = e['type']
        n = name_of(e.get('obj'))
        dec = self.decision(e.get('obj'), t) if e.get('obj') else None
        if k == 'start':
            return f'Görev: {e.get("n", len(self.objs))} küp, 5 kademe. Robot her küpe dokunarak sıcaklığını ölçüyor'
        if k == 'approach':
            return f'{n}: üstüne gidiliyor, parmaklar açık'
        if k == 'near':
            # baslik paneldeki status ile celismesin: YAKIN_ALAN gelene kadar 'iniyor'
            tp = self.tip(t)
            if tp and tp.get('status') in ('YAKIN_ALAN', 'TEMAS'):
                return f'{n}: parmaklar küpün iki yanında, dokunmadan (yakın alan: ölçüm geçersiz)'
            return f'{n}: parmaklar küpün iki yanına iniyor (henüz algılama alanı dışında)'
        if k == 'touch':
            return f'{n}: dokunuyor; yalnız iki parmak temastayken ölçüm geçerli'
        if k in ('decision', 'reject') and dec:
            lv = dec['level_i']
            return f'{n}: karar {c1(dec["temp"])} °C → {LEVEL_TR[lv]} → {react_short(lv, self.cfg)}'
        if k == 'carry':
            sp = e.get('speed', 1.0)
            fast = f' ({c1(sp)}× hızlı)' if sp > 1 else ''
            return f'{n}: {ZONE_TR.get(e.get("zone"), e.get("zone"))} bölgeye taşınıyor{fast}'
        if k == 'released':
            return f'{n}: {ZONE_TR.get(e.get("zone"), e.get("zone"))} bölgeye bırakıldı'
        if k in ('home', 'end'):
            return 'Görev bitti: kol başlangıç konumuna dönüyor'
        return ''

    def rows(self, t):
        evs = self.upto(t)
        out = []
        for o in self.objs:
            r = {'obj': o, 'temp': None, 'lv': None, 'res': '', 'active': False}
            for e in evs:
                if e.get('obj') != o:
                    continue
                r['active'] = True
                k = e['type']
                if k == 'decision':
                    r.update(temp=e['temp'], lv=e['level_i'],
                             res='uyarı veriliyor' if e['action'] == 'reddet' else 'taşınıyor')
                elif k == 'released':
                    r['res'] = f'{ZONE_TR.get(e.get("zone"), e.get("zone"))} bölgede'
            out.append(r)
        # uyari tepkisi bitince (sonraki kupe gecilince) sonuc yazisi
        cur = self.current_obj(t)
        for r in out:
            r['current'] = r['obj'] == cur
            if r['lv'] in (0, 4) and not r['current']:
                r['res'] = 'uyarı (ekranda sağ)' if r['lv'] == 0 else 'uyarı (ekranda sol)'
        return out


def react_short(lv, cfg):
    sp = cfg['level_speed']
    # yon dili: kisa yazilarda yalniz ekran yonu; uzun etiketlerde robot yonu + (ekranda ...)
    return ['bırak, uyarı pozu ekranda sağda', f'soğuk bölgeye taşı ({c1(sp[1])}×)',
            f'normal bölgeye taşı ({c1(sp[2])}×)', f'sıcak bölgeye hızlı taşı ({c1(sp[3])}×)',
            'hemen bırak, hızla çekil, uyarı pozu ekranda solda'][lv]


def react_long(lv, cfg):
    sp = cfg['level_speed']
    return ['ÇOK SOĞUK → bırak, yavaşça kalk, kol robotun SOLUNA (ekranda sağa): uyarı pozu',
            f'SOĞUK → soğuk bölgeye taşı ({c1(sp[1])}×)',
            f'ILIK → normal bölgeye taşı ({c1(sp[2])}×)',
            f'SICAK → sıcak bölgeye HIZLI taşı ({c1(sp[3])}×)',
            f'ÇOK SICAK → hemen bırak, HIZLA çekil ({c1(sp[4])}×), kol robotun SAĞINA (ekranda sola)'][lv]


WARN_RE = re.compile(r'^(COK SICAK|COK SOGUK): (\w+) (-?[\d.]+) C \((>=|<) (-?[\d.]+) C\), (.*)$')


def warning_tr(text):
    """thermal_pick'in ASCII uyari metni -> ekrandaki Turkce metin (sayilar ayni)."""
    m = WARN_RE.match(text or '')
    if not m:
        if 'GECERSIZ' in (text or ''):
            return 'ölçüm GEÇERSİZ: algılama alanında nesne yok'
        return 'uyarı'
    lvl, obj, val, op, edge, rest = m.groups()
    rest = {'el cekildi': 'el çekildi', 'dokunulmuyor': 'dokunulmuyor'}.get(rest, rest)
    return (f'{"ÇOK SICAK" if lvl == "COK SICAK" else "ÇOK SOĞUK"} · {name_of(obj)} {c1(float(val))} °C '
            f'{"≥" if op == ">=" else "<"} {float(edge):g} °C · {rest}')


# ---------------------------------------------------------------- cizim yardimcilari
def paste(canvas, img_bgr, x, y, w, h):
    img = cv2.resize(img_bgr, (w, h), interpolation=cv2.INTER_AREA)
    canvas.paste(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)), (x, y))


def chip(d, x, y, text, rgb, f, fg=(15, 15, 15), pad=10):
    tw = d.textlength(text, font=f)
    d.rounded_rectangle([x, y, x + tw + 2 * pad, y + f.size + 12], radius=8, fill=rgb)
    d.text((x + pad, y + 5), text, font=f, fill=fg)
    return tw + 2 * pad


ISLEC = {'=', '<', '>', '≥', '≤', '→', '±', '≈', '–'}


def rakamli(w):
    """Rakam iceren, harf icermeyen parca ('0,5', '20', '8/8', '%100,0', '1,', '(219')."""
    return any(ch.isdigit() for ch in w) and not any(ch.isalpha() for ch in w)


def sayi_mi(w):
    """Ardindan gelen parcaya (birimine) bagli sayi: rakamli ve noktalama ile bitmiyor."""
    return bool(w) and rakamli(w) and w[-1] not in '.,;:!?)'


def yapistir(text):
    """Satir sonu sayiyi biriminden ya da etiketinden ayirmasin. Bolunmez bosluga cevrilen bosluklar:
    sayidan sonraki ('0,5 LSB', '219 örnek'), sayidan onceki (onceki parca noktalama ile bitmiyorsa:
    'deneme 2', 'yerleşim 1') ve isleclerin (=, <, ≥, → ...) iki yanindaki ('σ = 0,5 LSB' tek parca)."""
    ws = text.split(' ')
    out = ws[0]
    for a, b in zip(ws, ws[1:]):
        a1, b0 = a.split(NBSP)[-1], b.split(NBSP)[0]
        bagla = (sayi_mi(a1) or a1 in ISLEC or b0 in ISLEC
                 or (bool(a1) and bool(b0) and rakamli(b0) and a1[-1] not in '.,;:!?)'))
        out += (NBSP if bagla else ' ') + b
    return out


def wrap(d, text, f, width):
    """Metni width'e gore satirlara boler; sayi-birim ve islec gruplari bolunmez (yapistir)."""
    out, line = [], ''
    for w in yapistir(text).split(' '):
        cand = (line + ' ' + w).strip(' ')
        if d.textlength(cand, font=f) <= width:
            line = cand
        else:
            if line:
                out.append(line)
            line = w
    if line:
        out.append(line)
    for k, ln in enumerate(out):
        son = ln.split()[-1] if ln.split() else ''
        if d.textlength(ln, font=f) > width + 0.5:
            print(f'UYARI: satir genislige sigmiyor ({d.textlength(ln, font=f):.0f} > {width}): "{ln}"')
        ilk = out[k + 1].split()[0] if k < len(out) - 1 and out[k + 1].split() else ''
        if k < len(out) - 1 and (sayi_mi(son) or son in ISLEC or ilk in ISLEC
                                 or (rakamli(ilk) and son[-1:] not in '.,;:!?)')):
            print(f'UYARI: satir sonu sayiyi / isleci ayiriyor: "{ln}" | "{out[k + 1]}"')
    return out


def arrow(d, pts, col, width=3, head=12, dashed=False):
    if dashed:
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(np.hypot(b[0] - a[0], b[1] - a[1]) / 14))
            for k in range(0, n, 2):
                p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                q = (a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n)
                d.line([p, q], fill=col, width=width)
    else:
        d.line(pts, fill=col, width=width, joint='curve')
    if head:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        ang = np.arctan2(y1 - y0, x1 - x0)
        left = (x1 - head * np.cos(ang - 0.45), y1 - head * np.sin(ang - 0.45))
        right = (x1 - head * np.cos(ang + 0.45), y1 - head * np.sin(ang + 0.45))
        d.polygon([(x1, y1), left, right], fill=col)


# ---------------------------------------------------------------- durum makinesi diyagrami
SM_POS = {'BASLA': (0, 0), 'EVE_DON': (2, 0), 'BITTI': (3, 0),
          'SEC': (0, 1), 'YAKLAS': (1, 1), 'DOKUN_OLC': (2, 1), 'SINIFLANDIR': (3, 1),
          'GECERSIZ': (1, 2), 'HATA': (0, 3),
          'TEPKI_SOGUK_UYARI': (1, 3), 'TEPKI_TASI': (2, 3), 'TEPKI_SICAK_UYARI': (3, 3)}
STATE_RGB = {'TEPKI_SOGUK_UYARI': LEVEL_RGB[0], 'TEPKI_TASI': LEVEL_RGB[2], 'TEPKI_SICAK_UYARI': LEVEL_RGB[4],
             'GECERSIZ': (230, 200, 90), 'HATA': (190, 190, 190)}


class SMGeom:
    def __init__(self, x0, y0, colw, rowh, bw, bh, lane=22, fn=None, fd=None, fl=None, pay=6):
        self.x0, self.y0, self.colw, self.rowh, self.bw, self.bh, self.lane = x0, y0, colw, rowh, bw, bh, lane
        # buyuk diyagramin yazi tipleri: durum adi, aciklama, ok etiketi
        self.fn, self.fd, self.fl = fn or F['sm_b'], fd or F['sm_d'], fl or F['lab']
        # kutular arasi kisa yatay okta etiketin iki yaninda kalmasi gereken toplam bosluk [px];
        # etiket sigmiyorsa iki satira bolunur (ok ve ucu gorunsun)
        self.pay = pay

    def c(self, s):
        col, row = SM_POS[s]
        return self.x0 + self.lane + 8 + self.bw / 2 + col * self.colw, self.y0 + self.lane + self.bh / 2 + row * self.rowh

    def box(self, s):
        cx, cy = self.c(s)
        return [cx - self.bw / 2, cy - self.bh / 2, cx + self.bw / 2, cy + self.bh / 2]

    def edges(self):
        """(kaynak, hedef, olay) -> nokta listesi. Kenarlar GECISLER'den; HATA'ya giden 'hareket
        hatasi' kenarlari cizimde HATA kutusunun aciklamasinda ozetlenir (5 kesik ok yerine)."""
        bw, bh, L = self.bw, self.bh, self.lane
        C = self.c
        top = lambda s, dx=0: (C(s)[0] + dx, C(s)[1] - bh / 2)       # noqa: E731
        bot = lambda s, dx=0: (C(s)[0] + dx, C(s)[1] + bh / 2)       # noqa: E731
        lef = lambda s: (C(s)[0] - bw / 2, C(s)[1])                  # noqa: E731
        rig = lambda s: (C(s)[0] + bw / 2, C(s)[1])                  # noqa: E731
        y_top = C('BASLA')[1] - bh / 2 - L * 0.8
        y_01 = (C('BASLA')[1] + C('SEC')[1]) / 2
        mid23 = (C('GECERSIZ')[1] + C('TEPKI_TASI')[1]) / 2
        y_bus = C('TEPKI_TASI')[1] + bh / 2 + L * 0.8
        x_left = C('SEC')[0] - bw / 2 - L
        e = {}
        e[('BASLA', 'SEC', 'hazir')] = [bot('BASLA'), top('SEC')]
        e[('BASLA', 'BITTI', 'hazir_degil')] = [top('BASLA'), (C('BASLA')[0], y_top), (C('BITTI')[0], y_top),
                                                top('BITTI')]
        e[('SEC', 'YAKLAS', 'nesne_var')] = [rig('SEC'), lef('YAKLAS')]
        e[('SEC', 'EVE_DON', 'nesne_kalmadi')] = [top('SEC', bw * 0.3), (C('SEC')[0] + bw * 0.3, y_01),
                                                  (C('EVE_DON')[0], y_01), bot('EVE_DON')]
        e[('EVE_DON', 'BITTI', 'evde')] = [rig('EVE_DON'), lef('BITTI')]
        e[('YAKLAS', 'DOKUN_OLC', 'yaklasildi')] = [rig('YAKLAS'), lef('DOKUN_OLC')]
        e[('DOKUN_OLC', 'SINIFLANDIR', 'olcum_gecerli')] = [rig('DOKUN_OLC'), lef('SINIFLANDIR')]
        e[('DOKUN_OLC', 'GECERSIZ', 'olcum_gecersiz')] = [bot('DOKUN_OLC'), (C('DOKUN_OLC')[0], C('GECERSIZ')[1]),
                                                          rig('GECERSIZ')]
        e[('GECERSIZ', 'YAKLAS', 'tekrar_dene')] = [top('GECERSIZ'), bot('YAKLAS')]
        e[('GECERSIZ', 'SEC', 'atla')] = [lef('GECERSIZ'), (C('SEC')[0] + bw * 0.25, C('GECERSIZ')[1]),
                                          bot('SEC', bw * 0.25)]
        e[('HATA', 'SEC', 'atla')] = [top('HATA', -bw * 0.25), bot('SEC', -bw * 0.25)]
        sx = C('SINIFLANDIR')[0]
        e[('SINIFLANDIR', 'TEPKI_SICAK_UYARI', 'cok_sicak')] = [bot('SINIFLANDIR', bw * 0.1),
                                                                top('TEPKI_SICAK_UYARI', bw * 0.1)]
        e[('SINIFLANDIR', 'TEPKI_SOGUK_UYARI', 'cok_soguk')] = [
            bot('SINIFLANDIR', -bw * 0.42), (sx - bw * 0.42, mid23 - L * 0.5),
            (C('TEPKI_SOGUK_UYARI')[0], mid23 - L * 0.5), top('TEPKI_SOGUK_UYARI')]
        e[('SINIFLANDIR', 'TEPKI_TASI', 'soguk|ilik|sicak')] = [
            bot('SINIFLANDIR', -bw * 0.2), (sx - bw * 0.2, mid23 + L * 0.5),
            (C('TEPKI_TASI')[0], mid23 + L * 0.5), top('TEPKI_TASI')]
        for s in ('TEPKI_SOGUK_UYARI', 'TEPKI_TASI', 'TEPKI_SICAK_UYARI'):
            e[(s, 'SEC', 'tepki_bitti')] = [bot(s), (C(s)[0], y_bus)]
        e[('BUS', 'SEC', 'tepki_bitti')] = [(C('TEPKI_SICAK_UYARI')[0], y_bus), (x_left, y_bus),
                                            (x_left, C('SEC')[1]), lef('SEC')]
        return e


def check_sm_edges():
    """Cizilen kenarlar GECISLER tablosuyla tutarli mi (hareket_hatasi kenarlari ozetlenir)."""
    drawn = set()
    for (a, b, ev) in SMGeom(0, 0, 1, 1, 1, 1).edges():
        if a == 'BUS':
            continue
        for ev1 in ev.split('|'):
            drawn.add((a, ev1 if ev1 not in ('soguk', 'ilik', 'sicak') else ev1, b))
    table = {(d.value, o.value, n.value) for (d, o), n in GECISLER.items() if o.value != 'hareket_hatasi'}
    missing = table - drawn
    if missing:
        print(f'UYARI: diyagramda olmayan gecisler: {sorted(missing)}')


def draw_sm(d, g, active=None, last=None, mini=False, dim_all=False, say=None):
    """Durum diyagrami. active: vurgulanan durum; last: (onceki, simdiki) son gecis.
    say: liste verilirse vurgulanan (parlak basilan) kutu ve ok yazilari eklenir (okuma sayimi)."""
    edge_col = (95, 100, 112)
    hot = HI
    w = 2 if mini else 3
    head = 7 if mini else 12
    fl = g.fl
    lh = fl.size + 3
    lasts = [] if last is None else (list(last) if isinstance(last, list) else [last])
    for (a, b, ev), pts in g.edges().items():
        on = any((a, b) == ls or (a == 'BUS' and ls[1] == 'SEC' and ls[0].startswith('TEPKI'))
                 or (b == 'SEC' and ev == 'tepki_bitti' and ls == (a, 'SEC')) for ls in lasts)
        col = hot if on else edge_col
        is_stub = ev == 'tepki_bitti' and a != 'BUS'
        arrow(d, pts, col, width=w + (1 if on else 0), head=0 if is_stub else head)
        if not mini and a != 'BUS' and not is_stub:
            lab = EVENT_TR.get(ev, ev)
            if ev == 'soguk|ilik|sicak':
                lab = 'soğuk | ılık | sıcak'
            elif ev in ('cok_soguk', 'cok_sicak'):
                lab = {'cok_soguk': 'çok soğuk', 'cok_sicak': 'çok sıcak'}[ev]
            (x0, y0), (x1, y1) = pts[-2], pts[-1]
            if len(pts) > 2:
                (x0, y0), (x1, y1) = pts[1], pts[2]
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            gap = g.colw - g.bw
            parts = [lab] if len(pts) > 2 or abs(y1 - y0) > 1 or d.textlength(lab, font=fl) < gap - g.pay else lab.split(' ')
            for j, part in enumerate(parts):
                tw = d.textlength(part, font=fl)
                yy = my - lh / 2 + (j - (len(parts) - 1) / 2) * lh
                d.rectangle([mx - tw / 2 - 3, yy - 1, mx + tw / 2 + 3, yy + lh], fill=BG)
                d.text((mx - tw / 2, yy), part, font=fl, fill=hot if on else DIM)
            if on and say is not None:
                say.append(lab)
        elif not mini and a == 'BUS':
            (x0, y0), (x1, y1) = pts[0], pts[1]
            lab = 'tepki bitti'
            tw = d.textlength(lab, font=fl)
            mx = (x0 + x1) / 2
            d.rectangle([mx - tw / 2 - 3, y0 - lh / 2 - 1, mx + tw / 2 + 3, y0 + lh / 2], fill=BG)
            d.text((mx - tw / 2, y0 - lh / 2), lab, font=fl, fill=DIM)
    if not mini:
        # HATA'ya giden 5 'hareket hatasi' kenari tek kesik ok olarak ozetlenir (soluk; GECISLER'de
        # YAKLAS, DOKUN_OLC ve uc TEPKI durumundan)
        n_hata = sum(1 for (_, o), nx in GECISLER.items() if o.value == 'hareket_hatasi' and nx.value == 'HATA')
        hx, hy = g.c('HATA')[0] + g.bw * 0.25, g.c('HATA')[1] - g.bh / 2
        arrow(d, [(hx, hy - 52), (hx, hy)], edge_col, width=w, head=head, dashed=True)
        d.text((hx + 12, hy - 52 - lh / 2 + 4), f'hareket hatası ({n_hata} durumdan)', font=fl, fill=DIM)
    for s in SM_POS:
        bx = g.box(s)
        is_on = s == active
        base = STATE_RGB.get(s)
        if is_on:
            fill = base or hot
            d.rounded_rectangle(bx, radius=8, fill=fill, outline=(255, 255, 255), width=3)
            fg = (15, 15, 15)
        else:
            d.rounded_rectangle(bx, radius=8, fill=(34, 38, 47), outline=base or (110, 116, 128),
                                width=2)
            fg = (120, 125, 135) if dim_all else TXT
        if mini:
            lab = STATE_SHORT[s]
            f = F['mini']
            tw = d.textlength(lab, font=f)
            d.text(((bx[0] + bx[2]) / 2 - tw / 2, (bx[1] + bx[3]) / 2 - 9), lab, font=f, fill=fg)
        else:
            lab = STATE_TR[s]
            tw = d.textlength(lab, font=g.fn)
            d.text(((bx[0] + bx[2]) / 2 - tw / 2, bx[1] + g.bh * 0.135), lab, font=g.fn, fill=fg)
            desc = STATE_DESC[s]
            tw2 = d.textlength(desc, font=g.fd)
            d.text(((bx[0] + bx[2]) / 2 - tw2 / 2, bx[1] + g.bh * 0.57), desc, font=g.fd,
                   fill=fg if is_on or dim_all else DIM)
            if max(tw, tw2) > g.bw - 8:
                print(f'UYARI: durum kutusu yazisi tasiyor ({s}: {max(tw, tw2):.0f} > {g.bw - 8})')
            if is_on and say is not None:
                say.extend([lab, desc])


# ---------------------------------------------------------------- panel ve tablolar
def tip_panel(d, x0, y0, w, h, tl, t):
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=PANEL)
    d.text((x0 + 24, y0 + 12), 'Parmak ucu sıcaklık sensörü (iki parmak ortalaması)', font=F['small_b'], fill=DIM)
    rec = tl.temp(t)
    tip = tl.tip(t)
    if rec is None:
        d.text((x0 + 24, y0 + 60), 'bekleniyor', font=F['lvl'], fill=DIM)
        return
    temp = rec['value']
    valid = bool(tip['valid']) if tip and tip.get('valid') is not None else rec.get('var', -1) >= 0
    status = tip.get('status') if tip else None
    lv = classify(temp, tl.edges)
    col = LEVEL_RGB[lv] if valid else TXT
    fb = tl.big
    d.text((x0 + 20, y0 + 38 + (92 - fb.size) * 0.6), f'{c1(temp)} °C', font=fb, fill=col)
    d.text((x0 + 26, y0 + 146), 'ham okuma (/gripper_temperature)', font=F['small'], fill=DIM)
    # gecerlilik
    if valid:
        chip(d, x0 + 430, y0 + 50, 'GEÇERLİ', OK_G, F['tag'])
    else:
        chip(d, x0 + 430, y0 + 50, 'GEÇERSİZ', (95, 100, 110), F['tag'], fg=(240, 240, 240))
    st = STATUS_TR.get(status, status or '')
    d.text((x0 + 432, y0 + 104), st, font=F['tab_b'], fill=TXT if valid else DIM)
    if status == 'YAKIN_ALAN' and tip:
        dl, dr = tip.get('dl'), tip.get('dr')
        ds = [v for v in (dl, dr) if v is not None and v >= 0]
        cl, cr = tip.get('cl'), tip.get('cr')
        if cl is None or cr is None:        # temas bayragi olmayan eski kayit: temas esiginden
            cdist = tl.cfg.get('contact_distance', 0.0015)
            cl, cr = (dl is not None and 0 <= dl <= cdist), (dr is not None and 0 <= dr <= cdist)
        if bool(cl) != bool(cr):
            # tasima sirasinda: bir parmak temasta (0,0 mm), oteki degil. Gecerlilik iki parmagin da
            # temasini ister; yalniz en yakin mesafeyi yazmak "0,0 mm ama GECERSIZ" gibi gorunuyordu
            d.text((x0 + 432, y0 + 132), 'tek parmak temasta', font=F['small'], fill=DIM)
            far = dr if cl else dl
            if far is not None and far >= 0:
                d.text((x0 + 432, y0 + 154), f'öteki: {c1(far * 1000)} mm', font=F['small'], fill=DIM)
        elif ds:
            d.text((x0 + 432, y0 + 136), f'en yakın: {c1(min(ds) * 1000)} mm', font=F['small'], fill=DIM)
    # kademe cubugu -30..100 C
    bx0, bx1, by = x0 + 30, x0 + w - 30, y0 + 200
    lo, hi = -30.0, 100.0

    def px(v):
        return bx0 + (min(max(v, lo), hi) - lo) / (hi - lo) * (bx1 - bx0)
    bounds = [lo] + list(tl.edges) + [hi]
    for i in range(5):
        d.rectangle([px(bounds[i]), by, px(bounds[i + 1]), by + 22], fill=LEVEL_RGB[i])
    for e in tl.edges:
        d.line([px(e), by - 5, px(e), by + 27], fill=TXT, width=2)
        lab = f'{e:g}'
        d.text((px(e) - d.textlength(lab, font=F['small']) / 2, by + 30), lab, font=F['small'], fill=DIM)
    m = px(temp)
    d.polygon([(m, by - 2), (m - 11, by - 20), (m + 11, by - 20)], fill=TXT)
    # karar satiri
    obj = tl.current_obj(t)
    dec = tl.decision(obj, t) if obj else None
    state = tl.state(t)
    if dec:
        d.text((x0 + 26, y0 + 268), f'Karar (düzeltilmiş): {c1(dec["temp"])} °C →', font=F['tab_b'], fill=TXT)
        chip(d, x0 + 26 + d.textlength(f'Karar (düzeltilmiş): {c1(dec["temp"])} °C → ', font=F['tab_b']),
             y0 + 262, LEVEL_TR[dec['level_i']], LEVEL_RGB[dec['level_i']], F['row_b'])
    elif state == 'DOKUN_OLC':
        d.text((x0 + 26, y0 + 268), 'Karar: geçerli örnekler toplanıyor, okuma oturuyor…', font=F['tab'], fill=DIM)
    else:
        d.text((x0 + 26, y0 + 268), 'Karar: yalnız temasla (GEÇERLİ ölçümle) verilir', font=F['tab'], fill=DIM)
    # son 15 s grafik, gecerli bolgeler yesil
    gx0, gy0, gx1, gy1 = x0 + 30, y0 + 312, x0 + w - 30, y0 + h - 20
    span = 15.0
    d.rectangle([gx0, gy0, gx1, gy1], outline=(60, 64, 72))
    tx = lambda tt: gx0 + (tt - (t - span)) / span * (gx1 - gx0)    # noqa: E731
    seg = None
    for r in tl.tips_between(t - span, t):
        if r.get('valid') and seg is None:
            seg = r['t']
        elif not r.get('valid') and seg is not None:
            d.rectangle([tx(seg), gy0 + 1, tx(r['t']), gy1 - 1], fill=(36, 60, 44))
            seg = None
    if seg is not None:
        d.rectangle([tx(seg), gy0 + 1, tx(t), gy1 - 1], fill=(36, 60, 44))
    d.text((gx0 + 8, gy0 + 6), 'son 15 s · yeşil: GEÇERLİ (temas)', font=F['small'], fill=DIM)
    hist = tl.history(t, span)
    if len(hist) > 1:
        pts = [(tx(r['t']), gy1 - (min(max(r['value'], lo), hi) - lo) / (hi - lo) * (gy1 - gy0)) for r in hist]
        d.line(pts, fill=col, width=3)


def table(d, x0, y0, w, h, tl, t, only=None):
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=PANEL)
    cols = [x0 + 14, x0 + 143, x0 + 235, x0 + 375]   # olculdu: kalin "Dondurma" 117, "-17,9 °C" 82, cip 128, "uyarı (ekranda sağ)" 196 px
    for c, lab in zip(cols, ['Küp', 'Karar', 'Kademe', 'Tepki']):
        d.text((c, y0 + 8), lab, font=F['small_b'], fill=DIM)
    rh = (h - 40) / 8
    for k, r in enumerate(r for r in tl.rows(t) if only is None or r['obj'] == only):
        y = y0 + 36 + k * rh
        if r['current']:
            d.rectangle([x0 + 4, y, x0 + w - 4, y + rh - 2], fill=(50, 55, 66))
        fcol = TXT if r['active'] else DIM
        d.text((cols[0], y + 4), name_of(r['obj']), font=F['row_b' if r['current'] else 'row'], fill=fcol)
        if r['temp'] is not None:
            d.text((cols[1], y + 4), f'{c1(r["temp"])} °C', font=F['row'], fill=TXT)
            chip(d, cols[2], y + 1, LEVEL_TR[r['lv']], LEVEL_RGB[r['lv']], F['chip'], pad=7)
        d.text((cols[3], y + 4), r['res'], font=F['row'], fill=fcol)


def overlay_box(ov_d, lines, f, cy, cx=640, alpha=200):
    lh = f.size + 14
    tw = max(ov_d.textlength(ln, font=f) for ln in lines)
    x = cx - tw / 2
    ov_d.rounded_rectangle([x - 30, cy - 18, x + tw + 30, cy + lh * len(lines) + 8], radius=16,
                           fill=(0, 0, 0, alpha))
    for k, ln in enumerate(lines):
        ov_d.text((cx - ov_d.textlength(ln, font=f) / 2, cy + k * lh), ln, font=f, fill=(255, 255, 255, 255))


def frame(tl, over_img, wrist_img, t, tag=None, hook=None, caption=None, only=None, speed=None):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    # genel bakis tam kadraj (uyari pozlarinda kol ust kenara kadar cikiyor; kirpma kesiyordu)
    paste(img, over_img, 0, 80, 1280, 720)
    if wrist_img is not None:
        paste(img, wrist_img, 1280, 80, 640, 480)
    d.rectangle([0, 0, W, 80], fill=(10, 11, 14))
    cap = caption or tl.caption(t)
    fcap = F['cap']
    while d.textlength(cap, font=fcap) > W - 48 and fcap.size > 22:
        fcap = font(fcap.size - 2, True)
    d.text((24, 40 - fcap.size / 2 - 2), cap, font=fcap, fill=TXT)
    d.rounded_rectangle([1292, 90, 1292 + d.textlength('bilek kamerası', font=F['small_b']) + 20, 120],
                        radius=8, fill=(10, 11, 14))
    d.text((1302, 93), 'bilek kamerası', font=F['small_b'], fill=TXT)
    tip_panel(d, 1280, 560, 640, 520, tl, t)
    # durum makinesi (mini) + tablo
    d.rectangle([0, 800, 700, 1080], fill=PANEL)
    state = tl.state(t)
    d.text((14, 806), 'Durum makinesi (/thermal/state):', font=F['small_b'], fill=DIM)
    if state:
        d.text((14 + d.textlength('Durum makinesi (/thermal/state): ', font=F['small_b']), 806),
               STATE_TR.get(state, state), font=F['small_b'], fill=HI)
    draw_sm(d, SMGeom(0, 832, 170, 52, 150, 32, lane=12), active=state, last=tl.transition(t), mini=True)
    table(d, 700, 800, 580, 280, tl, t, only=only)

    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    # tepki etiketi (kararla sonraki kupe gecis arasi)
    obj = tl.current_obj(t)
    dec = tl.decision(obj, t) if obj else None
    if dec and state in ('SINIFLANDIR', 'TEPKI_TASI', 'TEPKI_SOGUK_UYARI', 'TEPKI_SICAK_UYARI'):
        lv = dec['level_i']
        txt = react_long(lv, tl.cfg)
        fr = F['react']
        while od.textlength(txt, font=fr) > 1220 and fr.size > 18:
            fr = font(fr.size - 1, True)
        tw = od.textlength(txt, font=fr)
        # cok soguk uyari pozu ekranin sag ustune kalkiyor: etiket orayi ortmesin, alta (uyari bandinin
        # ustune) iner. Diger tepkilerde kol ya sola ya da alttaki bolgelere gider: etiket ustte.
        ly = 652 if lv == 0 else 96
        od.rounded_rectangle([16, ly, 16 + tw + 28, ly + 48], radius=10, fill=LEVEL_RGB[lv] + (225,))
        od.text((30, ly + 24 - fr.size / 2 - 2), txt, font=fr,
                fill=(255, 255, 255, 255) if lv in (1, 4) else (15, 15, 15, 255))
    # /thermal/warning bandi: video zamaninda ~2,5 s gorunur
    sp = speed or 1.0
    for wr in tl.warnings:
        if wr['t'] <= t <= wr['t'] + 2.5 * sp:
            txt = 'UYARI (/thermal/warning): ' + warning_tr(wr['text'])
            f = F['warn']
            while od.textlength(txt, font=f) > 1220 and f.size > 20:
                f = font(f.size - 2, True)
            tw = od.textlength(txt, font=f)
            od.rounded_rectangle([640 - tw / 2 - 24, 716, 640 + tw / 2 + 24, 716 + f.size + 26], radius=12,
                                 fill=(190, 30, 25, 235))
            od.text((640 - tw / 2, 728), txt, font=f, fill=(255, 255, 255, 255))
    if tag:
        tw = od.textlength(tag, font=F['tag'])
        od.rounded_rectangle([1280 - tw - 44, 150, 1280 - 16, 150 + 46], radius=10, fill=(200, 50, 40, 255))
        od.text((1280 - tw - 30, 157), tag, font=F['tag'], fill=(255, 255, 255, 255))
    if hook:
        # daha kucuk ve yari saydam: alttaki kupler/bolgeler gorunsun; uyari bandinin (716) ustunde biter
        overlay_box(od, hook, F['hook_s'], 596, alpha=140)
    return Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB')


# ---------------------------------------------------------------- aciklama kartlari
def soluk(rgb, k=0.5):
    """Onceki adimdan kalan renkli yazi / cerceve: zemin rengine dogru soldurulur."""
    return tuple(int(c * k + b * (1 - k)) for c, b in zip(rgb, BG))


def sensor_card(step, tl, cfg, hook_obj, t_lo, t_hi, dec):
    """Sensor karti. step 1: algilama bantlari + kayittaki dokunus egrisi; step 2: ortama donus;
    step 3: gurultu modeli + karar ortalamasi. Onceki adimin yazilari soluk kalir (sayilmaz)."""
    k = Kart(f'sensor_{step}')
    d = k.d
    ilk = step == 1
    k.yaz((80, 44), 'Parmak ucu sensörü: ne zaman ölçüm geçerli?', F['title'], TXT if ilk else DIM, yeni=ilk)
    # sol ust: algilama mesafesi bantlari (renkler sagdaki egrinin zemin renkleriyle ayni)
    cd, nr = cfg['contact_distance'] * 1000, cfg['near_range'] * 1000
    x0, y0 = 80, 170
    d.rounded_rectangle([x0, y0, x0 + 104, y0 + 130], radius=14, fill=(170, 175, 185) if ilk else (105, 109, 117))
    for j, w in enumerate(('parmak', 'ucu')):        # kutunun ne oldugu kutunun icinde
        k.yaz((x0 + 52 - d.textlength(w, font=F['small_b']) / 2, y0 + 38 + j * 28), w, F['small_b'],
              (20, 22, 28), yeni=ilk, sag=x0 + 104)
    bands = [(f'0 – {c1(cd)} mm', 'TEMAS', 'GEÇERLİ', OK_G),
             (f'{c1(cd)} – {nr:g} mm', 'YAKIN ALAN', 'GEÇERSİZ', (230, 200, 90)),
             (f'≥ {nr:g} mm', 'NESNE YOK', 'GEÇERSİZ', (165, 170, 180))]
    bx = x0 + 120
    for (rng, st, val, col), bw in zip(bands, (225, 290, 240)):
        d.rectangle([bx, y0, bx + bw - 8, y0 + 130], fill=tuple(int(c * (0.45 if ilk else 0.25)) for c in col),
                    outline=col if ilk else soluk(col), width=3)
        sag = bx + bw - 16
        k.yaz((bx + 12, y0 + 10), rng, F['band'], TXT if ilk else DIM, yeni=ilk, sag=sag)
        k.yaz((bx + 12, y0 + 50), st, F['band'], col if ilk else soluk(col, 0.6), yeni=ilk, sag=sag)
        k.yaz((bx + 12, y0 + 92), val, F['band_s'], TXT if ilk else DIM, yeni=ilk, sag=sag)
        bx += bw
    # sol alt: maddeler (her adimda yenisi eklenir)
    tau = float(cfg.get('tau_ambient', ThermalParams().tau_ambient))
    maddeler = [
        (2, f'Küpten ayrılınca okuma oda sıcaklığına yavaşça döner (τ = {c1(tau, 0 if tau.is_integer() else 1)} s).'),
        (3, f'Gürültü: ADC sayısına Gauss, σ = {c1(cfg["noise_lsb"])} LSB.'),
        (3, f'Karar: GEÇERLİ örneklerin {c1(cfg["avg_window_s"])} s ortalaması.'),
    ]
    y = 420
    for st, text in maddeler:
        if st > step:
            break
        cur = st == step
        for ln in wrap(d, text, F['kart'], 880):
            k.yaz((80, y), ln, F['kart'], TXT if cur else DIM, yeni=cur, sag=965)
            y += 48
        y += 34
    # sag: kayittaki gercek dokunus egrisi (yaklasma, temas, karar, ayrilma ve ortama donus)
    gx0, gy0, gx1, gy1 = 1060, 230, 1860, 800
    k.yaz((gx0, 172), f'Kayıttan: {name_of(hook_obj)} küpüne dokunma', F['mid_b'], TXT if ilk else DIM, yeni=ilk)
    tips = tl.tips_between(t_lo, t_hi)
    temps = [r for r in tl.temps if t_lo <= r['t'] <= t_hi]
    vals = [r['value'] for r in temps]
    lo = min(vals + [15.0]) - 5
    hi = max(vals + [dec['temp']]) + 8
    tx = lambda tt: gx0 + (tt - t_lo) / (t_hi - t_lo) * (gx1 - gx0)     # noqa: E731
    ty = lambda v: gy1 - (v - lo) / (hi - lo) * (gy1 - gy0)              # noqa: E731
    shade = {'TEMAS': (36, 66, 46), 'YAKIN_ALAN': (70, 62, 30)}
    seg_st, seg_t = None, None
    for r in tips + [{'t': t_hi, 'status': None}]:
        s = r.get('status')
        if s != seg_st:
            if seg_st in shade:
                d.rectangle([tx(seg_t), gy0 + 1, tx(r['t']), gy1 - 1], fill=shade[seg_st])
            seg_st, seg_t = s, r['t']
    d.rectangle([gx0, gy0, gx1, gy1], outline=(70, 74, 84))
    # eksen sayilari (soluk, sayilmaz): sicaklik 10 C'de bir, zaman 5 s'de bir
    for v in range(int(np.ceil(lo / 10) * 10), int(hi) + 1, 10):
        d.line([gx0, ty(v), gx1, ty(v)], fill=(45, 48, 56), width=1)
        lab = f'{v}'
        d.text((gx0 - 12 - d.textlength(lab, font=F['small']), ty(v) - 11), lab, font=F['small'], fill=DIM)
    d.text((gx0 - 12 - d.textlength('°C', font=F['small']), gy0 - 32), '°C', font=F['small'], fill=DIM)
    for s in range(0, int(t_hi - t_lo) + 1, 5):
        x = tx(t_lo + s)
        d.line([x, gy1, x, gy1 + 7], fill=(110, 114, 124), width=2)
        lab = f'{s} s'
        d.text((min(x - d.textlength(lab, font=F['small']) / 2, gx1 - d.textlength(lab, font=F['small'])), gy1 + 12),
               lab, font=F['small'], fill=DIM)
    if len(temps) > 1:
        d.line([(tx(r['t']), ty(r['value'])) for r in temps], fill=TXT, width=3)
    # karar noktasi
    xd = tx(dec['t'])
    d.line([xd, gy0, xd, gy1], fill=HI, width=2)
    lab = 'karar'
    tw = d.textlength(lab, font=F['tab_b'])
    k.yaz((max(gx0 + 8, xd - tw - 12), gy0 + 8), lab, F['tab_b'], HI if ilk else soluk(HI, 0.6), yeni=ilk, sag=gx1)
    return k


# buyuk durum diyagrami (kart): 4 sutun x 4 satir, yazi kutulara sigacak olculerde
SM_KART = dict(x0=185, y0=150, colw=410, rowh=185, bw=280, bh=84, lane=26, pay=44)


def sm_card(step_state, last, alt, ilk=False):
    """Durum makinesi karti: diyagram soluk, o adimin durumu ve gecisi vurgulu. Adimin aciklamasi
    vurgulanan kutunun icinde (STATE_DESC); alt: diyagramin altindaki alt yazi satirlari (bos olabilir)."""
    k = Kart(f'durum_{step_state}')
    d = k.d
    k.yaz((80, 36), f'Karar: {len(SM_POS)} durumlu durum makinesi', F['title'], TXT if ilk else DIM, yeni=ilk)
    g = SMGeom(fn=F['smn'], fd=F['smd'], fl=F['smlab'], **SM_KART)
    vurgulu = []
    draw_sm(d, g, active=step_state, last=last, dim_all=True, say=vurgulu)
    for t in vurgulu:
        k.say(t)
    y = 905
    for para in alt:
        for ln in wrap(d, para, F['kart_b'], 1640):
            tw = d.textlength(ln, font=F['kart_b'])
            k.yaz((W / 2 - tw / 2, y), ln, F['kart_b'], TXT)
            y += 54
    if y > H - 20:
        print(f'UYARI: durum karti alt yazisi tasiyor ({step_state}, y={y})')
    return k


def sinif_ifadesi(temp, lv, edges):
    """Kararin hangi sinira gore verildigi: '85,0 °C ≥ 50 °C → ÇOK SICAK'."""
    t = f'{c1(temp)} °C'
    if lv >= len(edges):
        return f'{t} ≥ {edges[-1]:g} °C → {LEVEL_TR[lv]}'
    if lv == 0:
        return f'{t} < {edges[0]:g} °C → {LEVEL_TR[lv]}'
    return f'{edges[lv - 1]:g} °C ≤ {t} < {edges[lv]:g} °C → {LEVEL_TR[lv]}'


def sm_adimlari(tl, res, inv_run, dec):
    """Durum karti adimlari: (durum, vurgulanan gecis(ler), alt yazi). Acilistaki kupun yolu adim adim;
    sonra GECERSIZ yolu (rapordaki ayri bos hedef testinin sayilariyla; --invalid-run verildiyse)."""
    lv = dec['level_i']
    tepki = 'TEPKI_SICAK_UYARI' if lv == 4 else 'TEPKI_SOGUK_UYARI' if lv == 0 else 'TEPKI_TASI'
    steps = [('SEC', None, []),
             ('YAKLAS', ('SEC', 'YAKLAS'), []),
             ('DOKUN_OLC', ('YAKLAS', 'DOKUN_OLC'), []),
             ('SINIFLANDIR', ('DOKUN_OLC', 'SINIFLANDIR'), [sinif_ifadesi(dec['temp'], lv, tl.edges)]),
             (tepki, ('SINIFLANDIR', tepki), [])]
    if inv_run:
        bos = next((r for r in inv_run['nesneler'] if r.get('gercek_sinif') == 'gecersiz'), None)
        seq = [g[2] for g in inv_run['gecisler'] if g[1] == 'GECERSIZ']
        if bos and seq:
            ng, nv = int(bos['n_gecersiz']), int(bos['n_gecerli'])
            n_vid = int(res['ozet'].get('gecersiz_olcum', 0) or 0)
            test = (f'Boş hedef testi (raporda): {ng} örneğin hepsi GEÇERSİZ.' if nv == 0 else
                    f'Boş hedef testi (raporda): {ng} örnek GEÇERSİZ, {nv} GEÇERLİ.')
            # sayilarin kaynagi "(raporda)" ile belli; bu kayit yalniz GECERSIZ'e girdiyse anilir
            kayit = '' if n_vid == 0 else f' Bu kayıtta {n_vid} geçersiz ölçüm oldu.'
            hedef = {'tekrar_dene': 'YAKLAS', 'atla': 'SEC'}
            last = [('DOKUN_OLC', 'GECERSIZ')] + [('GECERSIZ', hedef[ev]) for ev in dict.fromkeys(seq) if ev in hedef]
            steps.append(('GECERSIZ', last, [test + kayit]))
    return steps


# ---------------------------------------------------------------- sonuc kartlari
def parse_summary(path):
    """rapor/sonuclar/soru1_ozet.md: kosu tablosu + toplam satiri + ilk satirdaki sayilar."""
    with open(path, encoding='utf-8') as f:
        text = f.read()
    m = re.search(r'Kosu sayisi: (\d+); toplam nesne: (\d+); dogru siniflandirilan: (\d+) \(\*\*([\d.]+) %', text)
    head = dict(kosu=int(m.group(1)), nesne=int(m.group(2)), dogru=int(m.group(3)), oran=float(m.group(4)))
    m2 = re.search(r'Ortalama gorev suresi: simulasyon ([\d.]+) s', text)
    head['ort_sim'] = float(m2.group(1))
    runs = []
    for ln in text.splitlines():
        cells = [c.strip() for c in ln.strip().strip('|').split('|')]
        if len(cells) > 8 and cells[0].isdigit() and cells[1].startswith('yerlesim'):
            runs.append(dict(kosu=int(cells[0]), yerlesim=cells[1], nesne=int(cells[2]), dogru=int(cells[3]),
                             oran=cells[4], sure_sim=float(cells[7]), sure_duvar=float(cells[8])))
        if len(runs) >= head['kosu']:
            break
    return head, runs


KUNYE = 'rk6 · BLMU7619 Robot Teknolojileri · final projesi · Soru 1 · ROS 2 Lyrical + Gazebo Jetty'


def ortala(k, y, text, f, fill, cx=W / 2):
    k.yaz((cx - k.d.textlength(text, font=f) / 2, y), text, f, fill)


def kayit_card(res):
    """Turdan hemen sonra: bu video kaydinin kendi sonucu (degerlendirmeye dahil olmayan ayri kosu).
    Kaydin sim suresi kartta yok: degerlendirme ortalamasindan farkinin nedeni video/KURGU-NOTU.md'de."""
    oz = res['ozet']
    k = Kart('sonuc_kayit')
    tam = oz['dogru'] == oz['nesne_sayisi']
    yer = oz['yerlesim'].replace('yerlesim_', 'yerleşim' + NBSP)
    ortala(k, 330, 'Bu kayıt', F['sonuc'], TXT)
    ortala(k, 440, f'{oz["dogru"]}/{oz["nesne_sayisi"]} doğru', F['stat'], OK_G if tam else BAD)
    ortala(k, 630, f'({yer}, değerlendirme dışı)', F['stat_l'], TXT)
    return k


def end_card(summ):
    """Son kart: degerlendirme kosularinin ozeti (rapor/sonuclar/soru1_ozet.md). Kosu kosu tablo
    raporda; kartta toplam, oran ve ortalama gorev suresi."""
    head, runs = summ
    k = Kart('sonuc')
    d = k.d
    k.yaz((120, 170), f'Sonuç: {head["kosu"]} yerleşim · {head["nesne"]} küp · {head["dogru"]} doğru',
          F['sonuc'], TXT)
    tam = head['dogru'] == head['nesne']
    # hepsi dogruysa kosu kosu dokum gereksiz (baslik zaten soyluyor); degilse hangi kosuda kac dogru
    alt = '' if tam else '(koşular: ' + ', '.join(f'{r["dogru"]}/{r["nesne"]}' for r in runs) + ')'
    kutular = [(120, '%' + c1(head['oran']), 'doğru sınıflandırma', alt, OK_G if tam else BAD),
               (990, f'{c1(head["ort_sim"])} s', 'ortalama görev süresi (sim)', '', TXT)]
    for x, buyuk, etiket, not_, col in kutular:
        d.rounded_rectangle([x, 330, x + 810, 720 if alt else 660], radius=18, fill=PANEL)
        sag = x + 790
        k.yaz((x + 40, 360), buyuk, F['stat'], col, sag=sag)
        k.yaz((x + 44, 560), etiket, F['stat_l'], TXT, sag=sag)
        if not_:
            k.yaz((x + 44, 620), not_, F['stat_l'], TXT, sag=sag)
    d.text((120, 1040), KUNYE, font=F['small'], fill=DIM)       # kunye: soluk, sayilmaz
    return k


# ---------------------------------------------------------------- ana akis
def load_cfg():
    try:
        from ament_index_python.packages import get_package_share_directory
        share = get_package_share_directory('rk6_thermal')
        path = os.path.join(share, 'config', 'sicaklik_kademeleri.yaml')
    except Exception:       # noqa: BLE001
        path = os.path.join(os.path.dirname(__file__), '..', 'config', 'sicaklik_kademeleri.yaml')
    with open(path, encoding='utf-8') as f:
        p = yaml.safe_load(f)['/**']['ros__parameters']
    # gurultu: virtual_thermometer / thermal_monitor parametresi noise_lsb (varsayilan 0.5; launch'ta
    # degistirilmiyor). Ortama donus zaman sabiti: virtual_thermometer parametresi tau_ambient
    # (varsayilan thermal_model.ThermalParams; launch'ta degistirilmiyor)
    p.setdefault('noise_lsb', 0.5)
    p.setdefault('tau_ambient', ThermalParams().tau_ambient)
    return p


def kare_sayisi(t0, t1, speed):
    """play() ile ayni sayim: [t0, t1] araligi speed kat hizla kac video karesi eder."""
    k = 0
    while t0 + k * speed / FPS <= t1:
        k += 1
    return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', default='~/rk6_video_raw_soru1')
    ap.add_argument('--out', default='~/rk6_video_soru1')
    ap.add_argument('--results', default='~/rk6_video_soru1_results/soru1_kosu_video.json')
    ap.add_argument('--summary', required=True, help='rapor/sonuclar/soru1_ozet.md')
    ap.add_argument('--invalid-run', default='', help='bos hedef testi (rapor/sonuclar/soru1_gecersiz_testi.json)')
    ap.add_argument('--hook-obj', default='')
    ap.add_argument('--speed', type=float, default=3.0, help='tam turun hizi (en az; --max-total asilirsa yukselir)')
    ap.add_argument('--max-total', type=float, default=115.0,
                    help='toplam video suresi siniri [s]; asilacaksa tur hizi 0,1 adimlarla yukseltilir (0: kapali)')
    ap.add_argument('--cards-only', action='store_true',
                    help='yalniz kartlari <out>/kartlar/*.png yaz ve okuma tablosunu bas (frames/ ve cues.json degismez)')
    args, _ = ap.parse_known_args()
    raw, out = os.path.expanduser(args.raw), os.path.expanduser(args.out)
    over, o_t, wrist, w_t, rec = load(raw)
    cfg = load_cfg()
    tl = Timeline(rec, cfg)
    with open(os.path.expanduser(args.results), encoding='utf-8') as f:
        res = json.load(f)
    summ = parse_summary(os.path.expanduser(args.summary))

    def load_json(path):
        if not path:
            return None
        with open(os.path.expanduser(path), encoding='utf-8') as f:
            return json.loads(f.read().replace('NaN', 'null'))
    inv_run = load_json(args.invalid_run)
    check_sm_edges()
    fdir = os.path.join(out, 'frames')
    if not args.cards_only:
        if os.path.isdir(fdir):
            shutil.rmtree(fdir)
        os.makedirs(fdir)
    src_dt = (o_t[-1] - o_t[0]) / max(len(o_t) - 1, 1)
    print(f'{len(over)} genel bakis karesi ({1 / src_dt:.1f} Hz), {len(wrist)} bilek, {len(tl.events)} olay, '
          f'{len(tl.states)} durum, {len(tl.warnings)} uyari')

    n = [0]
    cache = {}

    def imread(p):
        if p not in cache:
            if len(cache) > 64:
                cache.clear()
            cache[p] = cv2.imread(p)
        return cache[p]

    def emit(img, k=1):
        for _ in range(k):
            img.save(os.path.join(fdir, f'{n[0]:06d}.jpg'), quality=92)
            n[0] += 1

    def over_at(t):
        i = max(0, bisect.bisect_right(o_t, t) - 1)
        return imread(over[i])

    def wrist_at(t):
        i = bisect.bisect_right(w_t, t) - 1
        return imread(wrist[i]) if i >= 0 else None

    cues = []

    def cue(kind, **kw):
        cues.append(dict(t=round(n[0] / FPS, 3), kind=kind, **kw))

    tips = tl.tips
    contact_all = [b['t'] for a, b in zip(tips, tips[1:]) if b['contact'] and not a['contact']]
    # tik yalniz her dokunusun ilk gercek temasinda (tasima sirasindaki temas titremesi sayilmaz)
    contact_on = sorted({next(tc for tc in contact_all if tc >= e['t']) for e in tl.events
                         if e['type'] == 'touch' and any(tc >= e['t'] for tc in contact_all)})

    def level_of_obj_at(t):
        o = tl.current_obj(t)
        dec = tl.decision(o, t) if o else None
        return dec['level_i'] if dec else 4

    def cue_events(t0, t1):
        for tc in contact_on:
            if t0 < tc <= t1:
                cue('dokun')
        for e in tl.events:
            if not t0 < e['t'] <= t1:
                continue
            if e['type'] == 'decision':
                cue('karar', obj=e.get('obj'), level=e['level_i'])
            elif e['type'] == 'released':
                cue('birak', obj=e.get('obj'))
        for wr in tl.warnings:
            if t0 < wr['t'] <= t1:
                cue('uyari', level=level_of_obj_at(wr['t']))

    def play(t0, t1, speed, **kw):
        """Kayittaki [t0, t1] araligini speed kat hizla (sim zamanina gore kare secerek) oynat."""
        k = 0
        t_prev = t0 - 1e-6
        while True:
            t = t0 + k * speed / FPS
            if t > t1:
                break
            cue_events(t_prev, t)
            t_prev = t
            emit(frame(tl, over_at(t), wrist_at(t), t, speed=speed, **{a: (v(k) if callable(v) else v)
                                                                       for a, v in kw.items()}))
            k += 1

    # ---- zamanlar: acilis (A, en sicak kup) ve tam tur
    hook_obj = args.hook_obj or max(res['nesneler'], key=lambda r: float(r['gercek_C']))['nesne']
    hook_true = next(float(r['gercek_C']) for r in res['nesneler'] if r['nesne'] == hook_obj)
    dec = tl.decision(hook_obj)
    t_touch = next(e['t'] for e in tl.events if e['type'] == 'touch' and e.get('obj') == hook_obj)
    t_c = next((tc for tc in contact_on if tc >= t_touch), t_touch)
    t_w = next((w['t'] for w in tl.warnings if w['t'] >= dec['t']), dec['t'] + 2.0)
    h0 = t_c + 0.02      # ilk kare: iki parmak temasta (GEÇERLİ)
    h1 = t_w + 1.3
    if h1 - h0 > 5.5:
        h0 = h1 - 5.5
    print(f'acilis: {hook_obj} temas {t_c:.2f}, karar {dec["t"]:.2f}, uyari {t_w:.2f} -> {h1 - h0:.2f} s')
    t_start = next(e['t'] for e in tl.events if e['type'] == 'start') - 0.5
    t_end = next((e['t'] for e in tl.events if e['type'] == 'end'), o_t[-1]) + 1.0

    # ---- kartlar: hepsi onceden cizilir; adim suresi o adimda ilk kez gorunen kelime sayisindan
    t_appr = next(e['t'] for e in tl.events if e['type'] == 'approach' and e.get('obj') == hook_obj)
    # egri karardan 7 s sonrasina kadar: kupten ayrildiktan sonra okumanin ortama donusu de gorunsun
    t_egri = min(dec['t'] + 7.0, tl.tt[-1])
    k_sensor = [('adim', dict(step=step), sensor_card(step, tl, cfg, hook_obj, t_appr, t_egri, dec))
                for step in (1, 2, 3)]
    k_durum = [('adim', dict(step=st), sm_card(st, last, alt, ilk=j == 0))
               for j, (st, last, alt) in enumerate(sm_adimlari(tl, res, inv_run, dec))]
    # sonuc: once bu kaydin kendi sonucu (tik), sonra degerlendirme ozeti (kapanis akoru)
    k_sonuc = [('adim', dict(step='kayit'), kayit_card(res)), ('sonuc', {}, end_card(summ))]
    kartlar = k_sensor + k_durum + k_sonuc
    kart_kare = sum(adim_kare(k.kelime) for _, _, k in kartlar)

    # ---- toplam sure korumasi: sinir asilacaksa tur hizi yukselir (ekrandaki etiket gercek hizi yazar)
    n_acilis = kare_sayisi(h0, h1, 1.0)

    def toplam_s(speed):
        return (n_acilis + kart_kare + kare_sayisi(t_start, t_end, speed)) / FPS
    sp = args.speed
    if args.max_total > 0 and toplam_s(sp) > args.max_total:
        while toplam_s(sp) > args.max_total and sp < 20.0:
            sp = round(sp + 0.1, 1)
        print(f'UYARI: {args.speed:g}× tur hiziyla toplam {toplam_s(args.speed):.1f} s, sinir {args.max_total:g} s '
              f'(acilis {n_acilis / FPS:.1f} s + kartlar {kart_kare / FPS:.1f} s + tur '
              f'{kare_sayisi(t_start, t_end, args.speed) / FPS:.1f} s). TUR HIZI {sp:g}× YAPILDI: toplam '
              f'{toplam_s(sp):.1f} s. Ayni hizi korumak icin --max-total 0 ver.')
    tag = f'{c1(sp, 0) if sp == int(sp) else c1(sp)}× hız'

    okuma = []

    def okuma_satiri(k, t0):
        kare = adim_kare(k.kelime)
        okuma.append(dict(adim=k.ad, baslangic_s=round(t0, 2), kelime=k.kelime, sure_s=round(kare / FPS, 2),
                          kelime_s=round(k.kelime / (kare / FPS), 2), yazilar=list(k.okunan)))
        return kare

    def okuma_yaz(hedef):
        print('Okuma hizi (sabit kart adimlari; olcut en cok %g kelime/s):' % OKUMA_KELIME_S)
        print('  %-26s %9s %7s %7s %9s' % ('adim', 'baslangic', 'kelime', 'sure', 'kelime/s'))
        for r in okuma:
            asim = '  UYARI' if r['kelime_s'] > OKUMA_KELIME_S else ''
            print(f'  {r["adim"]:<26s} {r["baslangic_s"]:8.2f}s {r["kelime"]:7d} {r["sure_s"]:6.2f}s '
                  f'{r["kelime_s"]:9.2f}{asim}')
        print(f'  toplam {sum(r["kelime"] for r in okuma)} kelime, {sum(r["sure_s"] for r in okuma):.1f} s kart; '
              f'en hizli adim {max(r["kelime_s"] for r in okuma):.2f} kelime/s')
        with open(hedef, 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'olcut_kelime_s': OKUMA_KELIME_S, 'tur_hizi': sp, 'toplam_s': round(toplam_s(sp), 2),
                       'acilis_s': round(n_acilis / FPS, 2), 'kart_s': round(kart_kare / FPS, 2),
                       'tur_s': round(kare_sayisi(t_start, t_end, sp) / FPS, 2), 'adimlar': okuma},
                      f, ensure_ascii=False, indent=1)

    if args.cards_only:
        kdir = os.path.join(out, 'kartlar')
        os.makedirs(kdir, exist_ok=True)
        t0 = n_acilis / FPS
        for j, (_, _, k) in enumerate(kartlar):
            if j == len(k_sensor) + len(k_durum):
                t0 += kare_sayisi(t_start, t_end, sp) / FPS       # sonuc kartlari turdan sonra
            k.img.save(os.path.join(kdir, f'{j + 1:02d}_{k.ad}.png'))
            t0 += okuma_satiri(k, t0) / FPS
        okuma_yaz(os.path.join(out, 'okuma_kartlar.json'))
        print(f'{len(kartlar)} kart -> {kdir}; tahmini toplam {toplam_s(sp):.1f} s (acilis {n_acilis / FPS:.1f} s, '
              f'kartlar {kart_kare / FPS:.1f} s, tur {kare_sayisi(t_start, t_end, sp) / FPS:.1f} s, {tag})')
        return

    def kart_yayinla(kind, kw, k):
        kare = okuma_satiri(k, n[0] / FPS)
        cue(kind, **kw)
        emit(k.img, kare)

    # ---- 1. acilis (A): en sicak kup
    hook_lines = [f'{summ[0]["kosu"]} yerleşim · {summ[0]["nesne"]} küp · {summ[0]["dogru"]} doğru']
    hook_cap = (f'{name_of(hook_obj)} ({hook_true:g} °C\'lik küp): dokundu → {LEVEL_TR[dec["level_i"]]} '
                f'→ uyarı verip elini çekiyor')
    cue('dokun')         # temas ani acilisin ilk karesi
    play(h0, h1, 1.0, hook=hook_lines, caption=hook_cap, only=hook_obj, tag='gerçek hız')
    n_hook = n[0]

    # ---- 2. aciklama kartlari: sensor, sonra durum makinesi (acilistaki kupun yolu + GECERSIZ yolu)
    for kind, kw, k in k_sensor + k_durum:
        kart_yayinla(kind, kw, k)
    print(f'aciklama bitti: {n[0] / FPS:.1f} s')

    # ---- 3. tam tur
    n_tour = n[0]
    play(t_start, t_end, sp, tag=tag,
         hook=lambda k: ([f'Baştan: {len(tl.objs)} küp, 5 kademe · {tag}'] if k < FPS * 2.5 else None))
    print(f'tam tur: {(n[0] - n_tour) / FPS:.1f} s video = {t_end - t_start:.1f} s sim / {sp:g}')

    # ---- 4. sonuc kartlari
    for kind, kw, k in k_sonuc:
        kart_yayinla(kind, kw, k)
    with open(os.path.join(out, 'cues.json'), 'w', encoding='utf-8') as f:
        json.dump({'duration': n[0] / FPS, 'cues': cues}, f, ensure_ascii=False, indent=1)
    kinds = {}
    for c in cues:
        kinds[c['kind']] = kinds.get(c['kind'], 0) + 1
    okuma_yaz(os.path.join(out, 'okuma.json'))
    print(f'{n[0]} kare ({n[0] / FPS:.1f} s; acilis {n_hook / FPS:.1f} s) -> {fdir}; ses isaretleri {kinds}')
    if args.max_total > 0 and n[0] / FPS > args.max_total:
        print(f'UYARI: toplam sure {n[0] / FPS:.1f} s, sinir {args.max_total:g} s')


if __name__ == '__main__':
    main()
