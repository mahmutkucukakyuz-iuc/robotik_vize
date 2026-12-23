"""Parametre karsilastirmasi: ayni kayitli surus (rosbag2), farkli haritalama ayarlariyla.

Her ayar icin: harita (bagdan_harita ile ayni cekirdek) -> .pgm/.yaml -> gercek izgarayla
karsilastirma -> ust uste cizim. Sonunda tum ayarlarin metrik tablosu (.md/.csv) ve haritalarin
yan yana goruntusu yazilir.

  ros2 run rk6_mapping parametre_karsilastir --bag ~/rt_q2_bags/k1 --cikti sonuclar/soru2_param
"""
import argparse
import os
import time

from . import layout as L
from .bag_mapper import map_from_bag, read_params
from .evaluate import write_metrics
from .map_io import load_map, save_map
from .metrics import compare, overlay_image, save_overlay_png
from .paths import default_layout

# (ad, aciklama, parametre ezmeleri)
DEFAULT_SETTINGS = [
    ('R005', 'cozunurluk 0.05 m (varsayilan)', {}),
    ('R010', 'cozunurluk 0.10 m', {'resolution': 0.10}),
    ('R020', 'cozunurluk 0.20 m', {'resolution': 0.20}),
    ('BOS_GUCLU', '0.05 m, l_free = -1.0 (tek bos gozlem baskin)', {'l_free': -1.0}),
    ('BOS_ZAYIF', '0.05 m, l_free = -0.1 (bos icin cok gozlem gerekir)', {'l_free': -0.1}),
    ('FILTRE_YOK', '0.05 m, siyirma filtresi ve ek isin maskesi kapali',
     {'min_incidence_deg': 0.0, 'ignore_beam_angles': '[]'}),
    ('MENZIL4', '0.05 m, max_range = 4 m', {'max_range': 4.0}),
    ('ISIN4', '0.05 m, beam_step = 4 (360 isin)', {'beam_step': 4}),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bag', required=True)
    ap.add_argument('--cikti', required=True, help='cikti on eki (orn. rapor/sonuclar/soru2_param)')
    ap.add_argument('--harita-dizini', default=None, help='ara .pgm/.yaml dizini (varsayilan: cikti yaninda)')
    ap.add_argument('--ortam', default=default_layout())
    ap.add_argument('--parametreler', default=None)
    ap.add_argument('--ayarlar', nargs='*', default=None, help='yalniz bu adlardaki ayarlar')
    a = ap.parse_args(argv)

    lay = L.load_layout(a.ortam)
    mdir = a.harita_dizini or (a.cikti + '_haritalar')
    os.makedirs(mdir, exist_ok=True)
    settings = [s for s in DEFAULT_SETTINGS if not a.ayarlar or s[0] in a.ayarlar]
    results, panels, desc_lines = [], [], []
    for name, desc, ov in settings:
        p = read_params(a.parametreler, [f'{k}={v}' for k, v in ov.items()])
        t0 = time.time()
        core, ns, no = map_from_bag(a.bag, p)
        dt = time.time() - t0
        g = core.grid
        prefix = os.path.join(mdir, f'harita_{name}')
        _, yml = save_map(prefix, g.to_occupancy(), g.resolution, (g.origin_x, g.origin_y, 0.0))
        data, meta = load_map(yml)   # kaydedilmis (trinary) haritayi degerlendir
        res = float(meta['resolution'])
        origin = meta['_origin'][:2]
        labels, vis = L.ground_truth(lay, res, origin=origin, shape=data.shape)
        frac = L.occupancy_fraction(lay, res, origin=origin, shape=data.shape)
        r = compare(data, labels, vis, res, frac)
        r['islem_suresi_s'] = dt
        results.append((name, r))
        panels.append((name, desc, data, labels, vis, res, origin, r))
        save_overlay_png(f'{a.cikti}_{name}_ust_uste.png', data, labels, vis, res, origin,
                         f'{name}: {desc}', r)
        desc_lines.append(f'- **{name}**: {desc}; parametreler: '
                          + ', '.join(f'{k}={p[k]}' for k in ['resolution', 'l_occ', 'l_free', 'l_min',
                                                               'l_max', 'max_range', 'beam_step',
                                                               'min_incidence_deg', 'ignore_beam_angles'])
                          + f'; islenen tarama {g.scans}/{ns}, sure {dt:.1f} s')
        print(f"{name:10s} dogruluk {r['dogruluk']:.4f} dolu P/R {r['dolu_precision']:.4f}/"
              f"{r['dolu_recall']:.4f} bos IoU {r['bos_iou']:.4f} kapsama {r['kapsama']:.4f} "
              f'({g.scans} tarama, {dt:.1f} s)')

    write_metrics(a.cikti, results, 'Soru 2: haritalama parametrelerinin harita kalitesine etkisi '
                  '(ayni rosbag surusu)')
    with open(a.cikti + '_metrikler.md', 'a', encoding='utf-8', newline='\n') as f:
        f.write(f'\nBag: `{os.path.abspath(a.bag)}`\n\nAyarlar:\n' + '\n'.join(desc_lines) + '\n')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    n = len(panels)
    cols = 2 if n <= 4 else 3
    rows = -(-n // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(6.2 * cols, 4.6 * rows), dpi=130, squeeze=False)
    for ax in axes.flat:
        ax.axis('off')
    for ax, (name, desc, data, labels, vis, res, origin, r) in zip(axes.flat, panels):
        h, w = labels.shape
        ax.imshow(overlay_image(data, labels, vis), origin='lower', interpolation='nearest',
                  extent=(origin[0], origin[0] + w * res, origin[1], origin[1] + h * res))
        ax.set_title(f"{name}: {desc}\ndogruluk {r['dogruluk']:.3f}, dolu P/R {r['dolu_precision']:.3f}/"
                     f"{r['dolu_recall']:.3f}, kapsama {r['kapsama']:.3f}", fontsize=8)
        ax.axis('on')
        ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(a.cikti + '_karsilastirma.png')
    plt.close(fig)
    print(f'yazildi: {a.cikti}_metrikler.md/.csv, {a.cikti}_karsilastirma.png, haritalar: {mdir}')


if __name__ == '__main__':
    main()
