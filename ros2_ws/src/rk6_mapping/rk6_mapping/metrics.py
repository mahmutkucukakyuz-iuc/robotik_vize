"""Uretilen haritayi gercek izgarayla hucre bazinda karsilastirma (ROS gerektirmez).

Harita sinifi (OccupancyGrid degeri v):  dolu: v >= 65,  bos: 0 <= v <= 25,  diger: bilinmeyen
(kaydedilmis .pgm haritasi zaten 100 / 0 / -1 degerlerine donusturulur.)

Tanimlar (GT = layout.ground_truth):
  dogruluk           : haritada BILINEN hucrelerde dogru siniflanan oran. Dogru: (dolu & GT_OCC)
                       ya da (bos & GT_FREE). Bina disinda (GT_OUTSIDE) bilinen her hucre HATA sayilir
                       (lazer duvarin arkasini goremez; oraya tasan isin gercek bir haritalama hatasidir).
                       Not: bos hucre dolu hucreden ~20 kat fazla oldugu icin dogruluk sinif
                       dengesizliginden etkilenir; asil olcutler dolu P/R/IoU ve bos IoU'dur.
  dengeli_dogruluk   : (dolu_recall + bos_recall) / 2  (sinif dengesizligini gidermek icin)
  dolu_precision     : |M_dolu ∩ GT_OCC| / |M_dolu|
  dolu_recall        : |M_dolu ∩ GORUNUR| / |GORUNUR|  (GORUNUR: bos alana 8-komsu dolu hucreler;
                       duvar ve engel icleri hicbir sensorle gorulemedigi icin paydadan cikarilir)
  dolu_iou           : |M_dolu ∩ GORUNUR| / |M_dolu ∪ GORUNUR|
  *_tol1             : 1 hucre toleransli (8-komsuluk) precision / recall
  bos_precision      : |M_bos ∩ GT_FREE| / |M_bos|
  bos_recall         : |M_bos ∩ GT_FREE| / |GT_FREE|
  bos_iou            : |M_bos ∩ GT_FREE| / |M_bos ∪ GT_FREE|
  kapsama            : (GT_FREE ∪ GORUNUR) hucrelerinden haritada bilinen olanlarin orani
  kacirilan_dolu_*   : GORUNUR olup haritada dolu olmayan hucrelerin haritadaki durumu (bos / bilinmeyen)
  dolu_recall_<kume> : (doluluk orani verilirse) GORUNUR hucreler, hucrenin engelle kaplanan alan
                       oranina gore uc kumede: yari_alti (< 0.5), yari (= 0.5), yari_ustu (> 0.5).
                       Duvar yuzleri 0.05 m izgarada hucre ortasindan gecer (oran tam 0.5).
"""
import numpy as np

from .layout import GT_FREE, GT_OCC, GT_OUTSIDE, _shift


def classify(data, occ_thresh=65, free_thresh=25):
    d = np.asarray(data).astype(np.int16)
    occ = d >= occ_thresh
    free = (d >= 0) & (d <= free_thresh)
    return occ, free


def _dilate8(a):
    out = a.copy()
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr or dc:
                out |= _shift(a, dr, dc)
    return out


def _ratio(a, b):
    return float(a) / float(b) if b else float('nan')


def compare(data, labels, visible_occ, resolution, frac=None):
    if np.asarray(data).shape != labels.shape:
        raise ValueError(f'boyut uyusmuyor: harita {np.asarray(data).shape}, gercek {labels.shape}')
    m_occ, m_free = classify(data)
    known = m_occ | m_free
    g_occ = labels == GT_OCC
    g_free = labels == GT_FREE
    vis = visible_occ
    tp_occ = m_occ & g_occ
    correct = (m_occ & g_occ) | (m_free & g_free)
    target = g_free | vis
    cell_area = resolution * resolution
    dolu_recall = _ratio((m_occ & vis).sum(), vis.sum())
    bos_recall = _ratio((m_free & g_free).sum(), g_free.sum())
    r = {
        'cozunurluk_m': resolution,
        'hucre_sayisi': int(labels.size),
        'bilinen_hucre': int(known.sum()),
        'harita_dolu': int(m_occ.sum()),
        'harita_bos': int(m_free.sum()),
        'gt_bos': int(g_free.sum()),
        'gt_gorunur_dolu': int(vis.sum()),
        'dogruluk': _ratio(correct.sum(), known.sum()),
        'dengeli_dogruluk': 0.5 * (dolu_recall + bos_recall),
        'dolu_precision': _ratio(tp_occ.sum(), m_occ.sum()),
        'dolu_recall': dolu_recall,
        'dolu_iou': _ratio((m_occ & vis).sum(), (m_occ | vis).sum()),
        'dolu_precision_tol1': _ratio((m_occ & _dilate8(g_occ)).sum(), m_occ.sum()),
        'dolu_recall_tol1': _ratio((vis & _dilate8(m_occ)).sum(), vis.sum()),
        'bos_precision': _ratio((m_free & g_free).sum(), m_free.sum()),
        'bos_recall': bos_recall,
        'bos_iou': _ratio((m_free & g_free).sum(), (m_free | g_free).sum()),
        'kapsama': _ratio((known & target).sum(), target.sum()),
        'bos_alani_m2_harita': float(m_free.sum() * cell_area),
        'bos_alani_m2_gercek': float(g_free.sum() * cell_area),
        'yanlis_dolu_hucre': int((m_occ & ~g_occ).sum()),
        'dolu_uzerinde_bos_hucre': int((m_free & g_occ).sum()),
        'dis_bolgede_bilinen': int((known & (labels == GT_OUTSIDE)).sum()),
        'kacirilan_dolu_bos': int((vis & m_free).sum()),
        'kacirilan_dolu_bilinmeyen': int((vis & ~known).sum()),
    }
    if frac is not None:
        eps = 1e-6
        for name, sel in (('yari_alti', frac < 0.5 - eps), ('yari', np.abs(frac - 0.5) <= eps),
                          ('yari_ustu', frac > 0.5 + eps)):
            s = vis & sel
            r[f'gorunur_{name}'] = int(s.sum())
            r[f'dolu_recall_{name}'] = _ratio((m_occ & s).sum(), s.sum())
    return r


def overlay_image(data, labels, visible_occ):
    """Ust uste cizim icin RGB [h, w, 3] (satir 0 altta). Renk anahtari LEGEND ile."""
    m_occ, m_free = classify(data)
    g_occ = labels == GT_OCC
    img = np.empty(labels.shape + (3,), dtype=np.float32)
    img[:] = LEGEND['bilinmeyen'][1]
    img[labels == GT_OUTSIDE] = LEGEND['degerlendirme_disi'][1]
    img[g_occ & ~visible_occ] = LEGEND['gorulemez_dolu'][1]
    img[visible_occ & ~m_occ] = LEGEND['kacirilan_dolu'][1]
    img[m_free & (labels == GT_FREE)] = LEGEND['dogru_bos'][1]
    img[m_free & (labels == GT_OUTSIDE)] = LEGEND['dis_bilinen'][1]
    img[m_free & g_occ] = LEGEND['yanlis_bos'][1]
    img[m_occ & g_occ] = LEGEND['dogru_dolu'][1]
    img[m_occ & ~g_occ] = LEGEND['yanlis_dolu'][1]
    return img


LEGEND = {
    'dogru_dolu': ('Dogru dolu (harita=dolu, gercek=dolu)', (0.0, 0.0, 0.0)),
    'yanlis_dolu': ('Yanlis dolu (harita=dolu, gercek=bos)', (0.9, 0.1, 0.1)),
    'kacirilan_dolu': ('Gorulebilir ama haritada dolu degil', (1.0, 0.6, 0.0)),
    'gorulemez_dolu': ('Engel ici (gorulemez)', (0.55, 0.55, 0.62)),
    'dogru_bos': ('Dogru bos', (1.0, 1.0, 1.0)),
    'yanlis_bos': ('Yanlis bos (harita=bos, gercek=dolu)', (0.75, 0.0, 0.75)),
    'dis_bilinen': ('Bina disinda bos isaretli (hata)', (0.0, 0.65, 0.55)),
    'bilinmeyen': ('Haritada bilinmeyen (gercek=bos)', (0.72, 0.84, 0.95)),
    'degerlendirme_disi': ('Bina disi (degerlendirme disi)', (0.93, 0.93, 0.88)),
}


def save_overlay_png(path, data, labels, visible_occ, resolution, origin, title='', metrics=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    img = overlay_image(data, labels, visible_occ)
    h, w = labels.shape
    ox, oy = origin[0], origin[1]
    fig, ax = plt.subplots(figsize=(11, 7), dpi=150)
    ax.imshow(img, origin='lower', extent=(ox, ox + w * resolution, oy, oy + h * resolution),
              interpolation='nearest')
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    if metrics:
        title = (title + '\n' if title else '') + (
            f"dogruluk {metrics['dogruluk']:.3f} | dolu P/R {metrics['dolu_precision']:.3f}/"
            f"{metrics['dolu_recall']:.3f} | bos IoU {metrics['bos_iou']:.3f} | kapsama {metrics['kapsama']:.3f}")
    ax.set_title(title, fontsize=10)
    handles = [Patch(facecolor=c, edgecolor='k', lw=0.3, label=t) for t, c in LEGEND.values()]
    ax.legend(handles=handles, loc='center left', bbox_to_anchor=(1.01, 0.5), fontsize=8)
    fig.tight_layout()
    # renk anahtari eksenin disinda: bbox_inches='tight' olmadan sag kenari kesiliyordu
    fig.savefig(path, bbox_inches='tight', pad_inches=0.15)
    plt.close(fig)
