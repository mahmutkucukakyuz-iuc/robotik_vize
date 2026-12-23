"""Harita kaydetme / okuma: nav2_map_server (map_saver_cli) ile ayni .pgm + .yaml bicimi.

Yazma (mode: trinary, nav2 map_saver ile ayni kural):
  deger == -1 (ya da 0..100 disi)   -> 205 (bilinmeyen, gri)
  deger <= rint(free_thresh * 100)   -> 254 (bos, beyaz)
  deger >= rint(occupied_thresh*100) -> 0   (dolu, siyah)
  arada                              -> 205
PGM'nin ilk satiri haritanin EN USTU (y en buyuk); OccupancyGrid'in satir 0'i en alttadir, bu
yuzden yazarken dikey cevrilir. YAML'daki origin, haritanin sol ALT kosesinin dunya konumudur.
"""
import math
import os

import numpy as np
import yaml

PIX_OCC = 0
PIX_FREE = 254
PIX_UNKNOWN = 205


def occupancy_to_pgm(data, occupied_thresh=0.65, free_thresh=0.25):
    """int8 [h, w] (satir 0 altta) -> uint8 PGM pikselleri [h, w] (satir 0 ustte)."""
    d = np.asarray(data).astype(np.int16)
    free_i = int(np.rint(free_thresh * 100.0))
    occ_i = int(np.rint(occupied_thresh * 100.0))
    pix = np.full(d.shape, PIX_UNKNOWN, dtype=np.uint8)
    valid = (d >= 0) & (d <= 100)
    pix[valid & (d <= free_i)] = PIX_FREE
    pix[valid & (d >= occ_i)] = PIX_OCC
    return np.flipud(pix)


def save_map(prefix, data, resolution, origin, occupied_thresh=0.65, free_thresh=0.25):
    """prefix.pgm ve prefix.yaml yazar. origin: (x, y) ya da (x, y, yaw). Donus: (pgm, yaml) yollari."""
    prefix = os.path.splitext(prefix)[0] if prefix.endswith(('.pgm', '.yaml')) else prefix
    d = os.path.dirname(os.path.abspath(prefix))
    os.makedirs(d, exist_ok=True)
    pix = occupancy_to_pgm(data, occupied_thresh, free_thresh)
    h, w = pix.shape
    pgm_path = prefix + '.pgm'
    yaml_path = prefix + '.yaml'
    with open(pgm_path, 'wb') as f:
        f.write(f'P5\n# CREATOR: rk6_mapping map_saver {resolution:.3f} m/pix\n{w} {h}\n255\n'.encode('ascii'))
        f.write(pix.tobytes())
    ox, oy = float(origin[0]), float(origin[1])
    oyaw = float(origin[2]) if len(origin) > 2 else 0.0
    with open(yaml_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'image: {os.path.basename(pgm_path)}\n')
        f.write('mode: trinary\n')
        f.write(f'resolution: {resolution:.3f}\n')
        f.write(f'origin: [{ox:.3f}, {oy:.3f}, {oyaw:g}]\n')
        f.write('negate: 0\n')
        f.write(f'occupied_thresh: {occupied_thresh:g}\n')
        f.write(f'free_thresh: {free_thresh:g}\n')
    return pgm_path, yaml_path


def read_pgm(path):
    """P5 (ikili) ya da P2 (metin) PGM okur; yorum satirlarini atlar. Donus: uint8 [h, w]."""
    with open(path, 'rb') as f:
        raw = f.read()
    tokens = []
    pos = 0
    n = len(raw)
    while len(tokens) < 4:
        while pos < n and raw[pos:pos + 1].isspace():
            pos += 1
        if raw[pos:pos + 1] == b'#':
            while pos < n and raw[pos:pos + 1] not in (b'\n', b'\r'):
                pos += 1
            continue
        start = pos
        while pos < n and not raw[pos:pos + 1].isspace():
            pos += 1
        tokens.append(raw[start:pos])
    magic, w, h, maxval = tokens[0], int(tokens[1]), int(tokens[2]), int(tokens[3])
    if maxval > 255:
        raise ValueError('16 bit PGM desteklenmiyor')
    if magic == b'P5':
        pos += 1  # baslik sonrasi tek bosluk karakteri
        return np.frombuffer(raw[pos:pos + w * h], dtype=np.uint8).reshape(h, w).copy()
    if magic == b'P2':
        vals = np.array(raw[pos:].split()[:w * h], dtype=np.int64)
        return vals.astype(np.uint8).reshape(h, w)
    raise ValueError(f'desteklenmeyen PGM: {magic!r}')


def load_map(yaml_path):
    """nav2 bicimli haritayi okur. Donus: (data int8 [h, w] satir 0 altta: -1/0/100, meta dict).

    nav2 map_server trinary okuma kurali: occ = (255 - p) / 255 (negate 0). occ > occupied_thresh
    -> 100, occ < free_thresh -> 0, aksi -1. map_saver'in yazdigi 205 (bilinmeyen) pikseli
    acikca -1 sayilir (free_thresh 0.25 ile 205 -> 0.196 bos gorunmesin).
    """
    with open(yaml_path, encoding='utf-8') as f:
        meta = yaml.safe_load(f)
    img = meta['image']
    if not os.path.isabs(img):
        img = os.path.join(os.path.dirname(os.path.abspath(yaml_path)), img)
    pix = np.flipud(read_pgm(img)).astype(np.float64)
    negate = int(meta.get('negate', 0))
    occ = pix / 255.0 if negate else (255.0 - pix) / 255.0
    data = np.full(pix.shape, -1, dtype=np.int8)
    data[occ > float(meta['occupied_thresh'])] = 100
    data[occ < float(meta['free_thresh'])] = 0
    if str(meta.get('mode', 'trinary')) == 'trinary':
        data[pix == PIX_UNKNOWN] = -1
    meta['_origin'] = [float(v) for v in meta['origin']]
    meta['_image_path'] = img
    if any(math.isnan(v) for v in meta['_origin']):
        raise ValueError('origin gecersiz')
    return data, meta
