"""Kaydedilmis haritayi (nav2 .yaml/.pgm) gercek izgarayla karsilastirir.

  ros2 run rk6_mapping harita_degerlendir --harita ~/harita.yaml --cikti sonuc/soru2_kesif
Uretilenler: <cikti>_ust_uste.png, <cikti>_metrikler.md, <cikti>_metrikler.csv
(metrikler.md sonunda: engel cevresinde haritada bilinmeyen kalan gercek bos hucreler, golge_sayilari)
Gercek izgara, haritanin kendi cozunurluk/origin/boyutuyla config/ortam.yaml'dan yeniden uretilir.
"""
import argparse
import csv
import math
import os

from . import layout as L
from .map_io import load_map
from .metrics import compare, save_overlay_png
from .paths import default_layout

ROWS = [
    ('dogruluk', 'Dogruluk (bilinen hucrelerde; bina disi bilinen = hata)'),
    ('dengeli_dogruluk', 'Dengeli dogruluk ((dolu R + bos R) / 2)'),
    ('dolu_precision', 'Dolu precision'),
    ('dolu_recall', 'Dolu recall (gorulebilir yuzeyler)'),
    ('dolu_iou', 'Dolu IoU'),
    ('dolu_precision_tol1', 'Dolu precision (1 hucre tolerans)'),
    ('dolu_recall_tol1', 'Dolu recall (1 hucre tolerans)'),
    ('bos_precision', 'Bos precision'),
    ('bos_recall', 'Bos recall'),
    ('bos_iou', 'Bos IoU'),
    ('kapsama', 'Kapsama (bos alan + gorulebilir yuzey)'),
    ('bos_alani_m2_harita', 'Haritada bos alan [m2]'),
    ('bos_alani_m2_gercek', 'Gercek bos alan [m2]'),
    ('bilinen_hucre', 'Bilinen hucre'),
    ('harita_dolu', 'Haritada dolu hucre'),
    ('yanlis_dolu_hucre', 'Yanlis dolu hucre'),
    ('dolu_uzerinde_bos_hucre', 'Engel uzerinde bos isaretli hucre'),
    ('dis_bolgede_bilinen', 'Bina disinda bilinen hucre'),
    ('kacirilan_dolu_bos', 'Kacirilan gorulebilir dolu: haritada bos'),
    ('kacirilan_dolu_bilinmeyen', 'Kacirilan gorulebilir dolu: haritada bilinmeyen'),
    ('gorunur_yari_alti', 'Gorulebilir dolu hucre, kaplama < 0.5'),
    ('dolu_recall_yari_alti', '  dolu recall (kaplama < 0.5)'),
    ('gorunur_yari', 'Gorulebilir dolu hucre, kaplama = 0.5'),
    ('dolu_recall_yari', '  dolu recall (kaplama = 0.5)'),
    ('gorunur_yari_ustu', 'Gorulebilir dolu hucre, kaplama > 0.5'),
    ('dolu_recall_yari_ustu', '  dolu recall (kaplama > 0.5)'),
]


def fmt(v):
    if v is None:
        return '-'
    if isinstance(v, float):
        return 'nan' if math.isnan(v) else f'{v:.4f}'
    return str(v)


def evaluate_file(yaml_path, layout_path):
    data, meta = load_map(yaml_path)
    lay = L.load_layout(layout_path)
    res = float(meta['resolution'])
    origin = meta['_origin'][:2]
    labels, vis = L.ground_truth(lay, res, origin=origin, shape=data.shape)
    frac = L.occupancy_fraction(lay, res, origin=origin, shape=data.shape)
    return data, labels, vis, res, origin, compare(data, labels, vis, res, frac)


def golge_sayilari(data, labels, lay, res, origin, pay_m=1.0):
    """Haritada bilinmeyen kalan gercek bos hucreler: toplam ve her engelin cevresinde (engelin
    sinir kutusu her yonde pay_m genisletilir). Neden ayirt edilmez: hucre hic gozlenmemis (engel
    arkasi golge) ya da gozlenip ara degerde (25 < deger < 65) kalmis olabilir.
    Donus: (toplam, [(ad, sayi), ...]); ad 'kutu (x, y)' / 'silindir (x, y)'."""
    import numpy as np
    from .metrics import classify
    occ, free = classify(data)
    unk = ~(occ | free) & (labels == L.GT_FREE)
    h, w = labels.shape
    X, Y = np.meshgrid(origin[0] + (np.arange(w) + 0.5) * res, origin[1] + (np.arange(h) + 0.5) * res)
    regs = [(f'kutu ({cx:.2f}, {cy:.2f})', cx - sx / 2, cy - sy / 2, cx + sx / 2, cy + sy / 2)
            for cx, cy, sx, sy, _h in lay.kutular]
    regs += [(f'silindir ({cx:.2f}, {cy:.2f})', cx - r, cy - r, cx + r, cy + r) for cx, cy, r, _h in lay.silindirler]
    out = []
    for name, x0, y0, x1, y1 in regs:
        sel = (X >= x0 - pay_m) & (X <= x1 + pay_m) & (Y >= y0 - pay_m) & (Y <= y1 + pay_m)
        out.append((name, int((unk & sel).sum())))
    return int(unk.sum()), out


def write_metrics(prefix, results, title):
    """results: [(ad, metrik dict)] -> prefix_metrikler.md / .csv"""
    names = [n for n, _ in results]
    with open(prefix + '_metrikler.md', 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# {title}\n\n')
        f.write('| Metrik | ' + ' | '.join(names) + ' |\n')
        f.write('|---|' + '---|' * len(names) + '\n')
        for k, label in [('cozunurluk_m', 'Cozunurluk [m]')] + ROWS:
            f.write(f'| {label} | ' + ' | '.join(fmt(r.get(k)) for _, r in results) + ' |\n')
        f.write('\nTanimlar: rk6_mapping/metrics.py basindaki aciklama. Dolu = deger >= 65, '
                'bos = 0..25 (nav2 trinary esikleri 0.65 / 0.25). Bos hucre dolu hucreden yaklasik '
                '20 kat fazla oldugu icin dogruluk sinif dengesizliginden etkilenir; asil olcutler '
                'dolu P/R/IoU, bos IoU ve dengeli dogruluktur. Kaplama: hucrenin engelle kaplanan '
                'alan orani (gercek izgara kaplama > 0 olan her hucreyi dolu sayar).\n')
    keys = ['cozunurluk_m'] + [k for k, _ in ROWS]
    with open(prefix + '_metrikler.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['ayar'] + keys)
        for n, r in results:
            w.writerow([n] + [fmt(r.get(k)) for k in keys])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--harita', required=True, help='nav2 bicimli harita .yaml')
    ap.add_argument('--ortam', default=default_layout())
    ap.add_argument('--cikti', required=True, help='cikti on eki (orn. sonuclar/soru2_kesif)')
    ap.add_argument('--baslik', default='Soru 2: uretilen harita - gercek plan karsilastirmasi')
    ap.add_argument('--bag', default=None, help='istege bagli: robot yolunu (/odom) harita uzerine ciz')
    a = ap.parse_args(argv)
    data, labels, vis, res, origin, r = evaluate_file(a.harita, a.ortam)
    os.makedirs(os.path.dirname(os.path.abspath(a.cikti)), exist_ok=True)
    save_overlay_png(a.cikti + '_ust_uste.png', data, labels, vis, res, origin, a.baslik, r)
    write_metrics(a.cikti, [(os.path.basename(a.harita), r)], a.baslik)
    toplam, golge = golge_sayilari(data, labels, L.load_layout(a.ortam), res, origin)
    with open(a.cikti + '_metrikler.md', 'a', encoding='utf-8', newline='\n') as f:
        f.write(f'\n## Haritada bilinmeyen kalan gercek bos hucreler (engel cevresine gore sayim)\n\n'
                f'Toplam: {toplam} hucre ({toplam * res * res:.2f} m2). Her engelin sinir kutusu 1 m '
                f'genisletilerek sayildi (komsu engellerin bolgeleri ortusebilir).\n\n'
                '| Engel (merkez, m) | Bilinmeyen gercek bos hucre |\n|---|---|\n')
        f.writelines(f'| {n} | {c} |\n' for n, c in golge)
    print(f'bilinmeyen kalan gercek bos hucre: {toplam}; ' + ', '.join(f'{n}: {c}' for n, c in golge if c))
    for k, label in ROWS:
        print(f'{label:50s} {fmt(r.get(k))}')
    print(f'yazildi: {a.cikti}_ust_uste.png, {a.cikti}_metrikler.md/.csv')
    if a.bag:
        save_path_png(a.cikti + '_yol.png', data, res, origin, a.bag)
        print(f'yazildi: {a.cikti}_yol.png')


def save_path_png(path, data, res, origin, bag):
    """Kaydedilen harita (gri tonlu, nav2 renkleri) ustune bag'deki /odom yolunu cizer."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np

    from .bag_mapper import iter_bag
    xs, ys = [], []
    for _topic, m in iter_bag(bag, topics=('/odom',)):
        xs.append(m.pose.pose.position.x)
        ys.append(m.pose.pose.position.y)
    xs, ys = np.array(xs), np.array(ys)
    length = float(np.hypot(np.diff(xs), np.diff(ys)).sum()) if xs.size > 1 else 0.0
    img = np.full(data.shape, 205, dtype=np.uint8)
    img[data == 0] = 254
    img[data == 100] = 0
    h, w = data.shape
    fig, ax = plt.subplots(figsize=(10, 7), dpi=150)
    ax.imshow(img, cmap='gray', vmin=0, vmax=255, origin='lower', interpolation='nearest',
              extent=(origin[0], origin[0] + w * res, origin[1], origin[1] + h * res))
    ax.plot(xs, ys, '-', color='#1f77b4', lw=0.9, label=f'robot yolu ({length:.1f} m)')
    if xs.size:
        ax.plot(xs[0], ys[0], 'o', color='#2ca02c', label='baslangic')
        ax.plot(xs[-1], ys[-1], 's', color='#d62728', label='bitis')
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    ax.set_title('Soru 2: kaydedilen harita ve surus sirasinda robotun yolu (/odom)')
    ax.legend(loc='upper right', fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


if __name__ == '__main__':
    main()
