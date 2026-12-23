"""config/ortam.yaml -> worlds/rk6_harita_dunyasi.sdf + ortam goruntusu (ustten) + gercek izgara.

  ros2 run rk6_mapping dunya_uret                        # kaynak agacindaki dosyalari yeniler
  ros2 run rk6_mapping dunya_uret --png /tmp/ortam.png --gt-cozunurluk 0.05 --gt-png /tmp/gt.png
"""
import argparse
import os

from . import layout as L
from .paths import default_layout, package_root


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ortam', default=default_layout())
    ap.add_argument('--sdf', default=os.path.join(package_root(), 'worlds', 'rk6_harita_dunyasi.sdf'))
    ap.add_argument('--png', default=None, help='ortamin ustten goruntusu (PNG)')
    ap.add_argument('--gt-png', default=None, help='gercek doluluk izgarasi goruntusu (PNG)')
    ap.add_argument('--gt-cozunurluk', type=float, default=0.05)
    a = ap.parse_args(argv)

    lay = L.load_layout(a.ortam)
    for res in (0.05, 0.10, 0.20):
        bad = L.faces_on_cell_boundary(lay, res)
        if bad:
            print(f'UYARI: {res} m izgarada hucre sinirina denk gelen yuzeyler: {bad[:6]}')
    with open(a.sdf, 'w', encoding='utf-8', newline='\n') as f:
        f.write(L.generate_sdf(lay))
    print(f'SDF yazildi: {a.sdf}')
    if a.png:
        L.render_layout_png(lay, a.png)
        print(f'ortam goruntusu: {a.png}')
    if a.gt_png:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        import numpy as np
        labels, vis = L.ground_truth(lay, a.gt_cozunurluk)
        img = np.zeros(labels.shape + (3,))
        img[labels == L.GT_FREE] = (1, 1, 1)
        img[labels == L.GT_OUTSIDE] = (0.93, 0.93, 0.88)
        img[labels == L.GT_OCC] = (0.55, 0.55, 0.62)
        img[vis] = (0, 0, 0)
        h, w = labels.shape
        ox, oy = lay.harita_origin
        fig, ax = plt.subplots(figsize=(9, 6.8), dpi=150)
        ax.imshow(img, origin='lower', interpolation='nearest',
                  extent=(ox, ox + w * a.gt_cozunurluk, oy, oy + h * a.gt_cozunurluk))
        ax.set_title(f'Gercek doluluk izgarasi ({a.gt_cozunurluk} m): siyah = gorulebilir dolu, '
                     'gri = engel ici, beyaz = bos')
        ax.set_xlabel('x [m]')
        ax.set_ylabel('y [m]')
        fig.tight_layout()
        fig.savefig(a.gt_png)
        plt.close(fig)
        print(f'gercek izgara: {a.gt_png} (bos {int((labels == L.GT_FREE).sum())}, '
              f'dolu {int((labels == L.GT_OCC).sum())}, gorulebilir dolu {int(vis.sum())} hucre)')


if __name__ == '__main__':
    main()
