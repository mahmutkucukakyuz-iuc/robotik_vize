"""Sinir (frontier) tabanli kesif icin izgara islemleri ve planlayici (ROS gerektirmez).

Planlama kaba bir izgarada (plan_res, orn. 0.10 m) yapilir: harita bloklara bolunur,
  dolu    : blokta deger >= occ_thresh (50) olan hucre var (temkinli)
  bos     : dolu degil ve blokta en az bir gozlenmis bos hucre (0 <= v < occ_thresh) var
  bilinmez: bloktaki tum hucreler -1
Sinir hucresi: bos olup 4-komsularindan biri bilinmeyen olan hucre. Sinir hucreleri 8-komsulukla
kumelere ayrilir, kucuk kumeler atilir. Robottan tum hucrelere Dijkstra (8-komsu, duvara yakin
hucrelere ek maliyet) bir kez calistirilir; en dusuk (yol uzunlugu - kazanc * kume boyu) puanli
kumenin bakis noktasi hedef olur.

Bakis noktasi ve yeniden deneme: kumenin "hedef hucreleri", sinir hucrelerine 4-komsu bilinmeyen
hucrelerdir (robotun gormesi gereken yer). Bir hucreden bir hedef hucre, aradaki hucrelerin hepsi
bos olan bir Bresenham cizgisiyle (gorus hatti) ve menzil icinde gorulebiliyorsa "gorulur".
Ilk denemede kumeye reach_m icindeki, en az min_visible hedef goren ve yolu en kisa hucre secilir.
Robot oraya gittigi halde kume duruyorsa (temizlenmediyse) kume atilmaz: onceki bakis
noktalarindan en az sep_m uzak, gorebildigi hedef sayisi yuksek baska bir bakis noktasi denenir.
Kume basina max_attempts deneme yapilir; deneme hakki ya da aday bakis noktasi kalmayinca kume
gozlenemez sayilir.
"""
import heapq
import math

import cv2
import numpy as np

FREE, OCC, UNKNOWN = 0, 1, 2


def coarse_grid(data, factor, occ_thresh=50):
    """int8 OccupancyGrid dizisi [h, w] -> kaba izgara durumlari [h/f, w/f] (FREE/OCC/UNKNOWN)."""
    d = np.asarray(data).astype(np.int16)
    f = max(int(factor), 1)
    h, w = d.shape
    H, W = -(-h // f), -(-w // f)
    pad = np.full((H * f, W * f), -1, dtype=np.int16)
    pad[:h, :w] = d
    b = pad.reshape(H, f, W, f)
    occ = (b >= occ_thresh).any(axis=(1, 3))
    free = ((b >= 0) & (b < occ_thresh)).any(axis=(1, 3)) & ~occ
    out = np.full((H, W), UNKNOWN, dtype=np.uint8)
    out[free] = FREE
    out[occ] = OCC
    return out


def frontier_mask(state):
    free = state == FREE
    unk = state == UNKNOWN
    nb = np.zeros_like(unk)
    nb[1:, :] |= unk[:-1, :]
    nb[:-1, :] |= unk[1:, :]
    nb[:, 1:] |= unk[:, :-1]
    nb[:, :-1] |= unk[:, 1:]
    return free & nb


def clusters(mask, min_size=1):
    """8-komsu bagli bilesenler: [(hucre_indeksleri (N, 2) satir/sutun), ...] boyuta gore."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    out = []
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= min_size:
            out.append(np.argwhere(lab == i))
    return out


def clearance(state, res):
    """Her hucrenin en yakin dolu hucreye uzakligi [m]."""
    notocc = (state != OCC).astype(np.uint8)
    return cv2.distanceTransform(notocc, cv2.DIST_L2, 5) * res


def traversable_mask(state, clear_m, robot_radius, unknown_ok=False):
    ok = (state == FREE) | ((state == UNKNOWN) if unknown_ok else False)
    return ok & (clear_m > robot_radius)


_NB = [(-1, -1, math.sqrt(2)), (-1, 0, 1.0), (-1, 1, math.sqrt(2)), (0, -1, 1.0), (0, 1, 1.0),
       (1, -1, math.sqrt(2)), (1, 0, 1.0), (1, 1, math.sqrt(2))]


def dijkstra(trav, start, res, clear_m=None, clear_dist=0.5, clear_weight=2.0):
    """trav: gecilebilir maske, start: (satir, sutun). Donus: (mesafe [m] dizisi, ebeveyn dizisi)."""
    h, w = trav.shape
    dist = np.full((h, w), np.inf)
    parent = np.full((h, w), -1, dtype=np.int64)
    if clear_m is not None:
        pen = 1.0 + clear_weight * np.clip((clear_dist - clear_m) / clear_dist, 0.0, 1.0)
    else:
        pen = np.ones((h, w))
    tr = trav.tolist()
    pl = pen.tolist()
    dl = [[math.inf] * w for _ in range(h)]
    pa = [[-1] * w for _ in range(h)]
    sr, sc = start
    dl[sr][sc] = 0.0
    pq = [(0.0, sr, sc)]
    while pq:
        dcur, r, c = heapq.heappop(pq)
        if dcur > dl[r][c]:
            continue
        for dr, dc, step in _NB:
            r2, c2 = r + dr, c + dc
            if 0 <= r2 < h and 0 <= c2 < w and tr[r2][c2]:
                if dr and dc and not (tr[r][c2] and tr[r2][c]):   # kose kesme yok
                    continue
                nd = dcur + step * res * pl[r2][c2]
                if nd < dl[r2][c2]:
                    dl[r2][c2] = nd
                    pa[r2][c2] = r * w + c
                    heapq.heappush(pq, (nd, r2, c2))
    dist[:] = np.array(dl)
    parent[:] = np.array(pa)
    return dist, parent


def extract_path(parent, goal):
    h, w = parent.shape
    r, c = goal
    path = [(r, c)]
    idx = parent[r, c]
    guard = h * w
    while idx >= 0 and guard > 0:
        r, c = divmod(int(idx), w)
        path.append((r, c))
        idx = parent[r, c]
        guard -= 1
    path.reverse()
    return path


def nearest_traversable(trav, cell, max_cells):
    """cell gecilemezse (duvara cok yakin) max_cells yaricap icindeki en yakin gecilebilir hucre."""
    r0, c0 = cell
    h, w = trav.shape
    if 0 <= r0 < h and 0 <= c0 < w and trav[r0, c0]:
        return cell
    best = None
    for rad in range(1, max_cells + 1):
        for r in range(r0 - rad, r0 + rad + 1):
            for c in range(c0 - rad, c0 + rad + 1):
                if 0 <= r < h and 0 <= c < w and trav[r, c]:
                    d = (r - r0) ** 2 + (c - c0) ** 2
                    if best is None or d < best[0]:
                        best = (d, (r, c))
        if best:
            return best[1]
    return None


def line_of_sight(state, a, b, blocking=(OCC, UNKNOWN)):
    """Hucre ciftleri arasinda gorus hatti. a, b: (K, 2) satir/sutun (ya da tek cift).

    grid.bresenham ile ayni tamsayi Bresenham adimlari; uc hucreler HARIC aradaki hucrelerden
    hicbiri `blocking` durumunda degilse True. Donus: (K,) bool.
    """
    a = np.asarray(a, dtype=np.int64).reshape(-1, 2)
    b = np.asarray(b, dtype=np.int64).reshape(-1, 2)
    blk = np.isin(state, np.asarray(blocking))
    x, y = a[:, 1].copy(), a[:, 0].copy()
    x1, y1 = b[:, 1], b[:, 0]
    dx = np.abs(x1 - x)
    dy = -np.abs(y1 - y)
    sx = np.where(x < x1, 1, -1)
    sy = np.where(y < y1, 1, -1)
    err = dx + dy
    steps = np.maximum(dx, -dy)
    ok = np.ones(a.shape[0], dtype=bool)
    kmax = int(steps.max()) if steps.size else 0
    for k in range(1, kmax):
        mv = steps >= k                       # bitmis cizgiler uc hucrede kalir (dizin disina cikmaz)
        e2 = 2 * err
        mx = mv & (e2 >= dy)
        my = mv & (e2 <= dx)
        err = err + np.where(mx, dy, 0) + np.where(my, dx, 0)
        x = np.where(mx, x + sx, x)
        y = np.where(my, y + sy, y)
        ok &= ~((steps > k) & blk[y, x])
    return ok


def frontier_targets(state, cells, max_targets=32):
    """Kumenin hedef hucreleri: sinir hucrelerine 4-komsu bilinmeyen hucreler (en fazla max_targets,
    esit aralikla secilir; sonuc deterministik)."""
    h, w = state.shape
    out = set()
    for r, c in cells:
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            r2, c2 = int(r) + dr, int(c) + dc
            if 0 <= r2 < h and 0 <= c2 < w and state[r2, c2] == UNKNOWN:
                out.add((r2, c2))
    t = np.array(sorted(out), dtype=np.int64).reshape(-1, 2)
    if len(t) > max_targets:
        t = t[np.linspace(0, len(t) - 1, max_targets).round().astype(int)]
    return t


def visible_counts(state, viewpoints, targets, max_range_cells):
    """Her bakis noktasindan menzil icinde ve gorus hatti olan hedef hucre sayisi. Donus: (N,) int."""
    vp = np.asarray(viewpoints, dtype=np.int64).reshape(-1, 2)
    tg = np.asarray(targets, dtype=np.int64).reshape(-1, 2)
    if not len(vp) or not len(tg):
        return np.zeros(len(vp), dtype=np.int64)
    a = np.repeat(vp, len(tg), axis=0)
    b = np.tile(tg, (len(vp), 1))
    inr = ((a - b) ** 2).sum(axis=1) <= max_range_cells ** 2
    vis = np.zeros(len(a), dtype=bool)
    if inr.any():
        vis[inr] = line_of_sight(state, a[inr], b[inr])
    return vis.reshape(len(vp), len(tg)).sum(axis=1)


def cells_to_world(cells, res, origin):
    cells = np.asarray(cells).reshape(-1, 2)
    return np.stack([origin[0] + (cells[:, 1] + 0.5) * res, origin[1] + (cells[:, 0] + 0.5) * res], axis=1)


def world_to_cells(cells_xy, res, origin, shape):
    """Dunya koordinatlari (K, 2) -> izgara icindeki (satir, sutun) hucreleri (M, 2)."""
    p = np.asarray(cells_xy, dtype=np.float64).reshape(-1, 2)
    c = np.floor((p[:, 0] - origin[0]) / res).astype(int)
    r = np.floor((p[:, 1] - origin[1]) / res).astype(int)
    ok = (r >= 0) & (r < shape[0]) & (c >= 0) & (c < shape[1])
    return np.stack([r[ok], c[ok]], axis=1)


def footprint(shape, cells_xy, res, origin, radius_m):
    """Dunya koordinatli hucrelerin plan izgarasindaki maskesi, radius_m kadar genisletilmis."""
    m = np.zeros(shape, dtype=np.uint8)
    rc = world_to_cells(cells_xy, res, origin, shape)
    if len(rc):
        m[rc[:, 0], rc[:, 1]] = 1
    k = int(round(radius_m / res))
    if k > 0:
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
    return m.astype(bool)


def _far_from(xy, pts, radius):
    """xy (N, 2) noktalarindan pts'nin hepsine en az radius uzak olanlar (N,) bool."""
    if not len(pts) or radius <= 0:
        return np.ones(len(xy), dtype=bool)
    p = np.asarray(pts, dtype=np.float64).reshape(-1, 2)
    d2 = ((xy[:, None, :] - p[None, :, :]) ** 2).sum(axis=2)
    return d2.min(axis=1) >= radius ** 2


def choose_viewpoint(state, dist, reachable, res, cells, targets, tried_xy=(), sep_m=0.8,
                     view_range_m=3.5, min_visible=3, origin=(0.0, 0.0), blacklist=(),
                     black_radius_m=0.6, stride=2, good_frac=0.7):
    """Kume icin bakis noktasi: (satir, sutun, yol [m], gorulen hedef) ya da None.

    Aday: ulasilabilir, kumeye view_range_m icinde (stride ile seyreltilmis) hucre; denenmis bakis
    noktalarina (tried_xy) en az sep_m, kara listeye en az black_radius_m uzak; en az min_visible
    hedef hucreyi (kumenin hedefi daha azsa hepsini) goruyor. Adaylardan en cok hedef gorenin good_frac katindan fazlasini gorenler
    icinde yolu en kisa olan secilir (cok gormek ile kisa yol arasinda denge).
    """
    k = max(int(round(view_range_m / res)), 1)
    m = np.zeros(state.shape, dtype=np.uint8)
    m[cells[:, 0], cells[:, 1]] = 1
    near = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))).astype(bool)
    sub = np.zeros_like(near)
    s = max(int(stride), 1)
    sub[::s, ::s] = True
    cand = np.argwhere(near & reachable & sub)
    if not len(cand) or not len(targets):
        return None
    xy = cells_to_world(cand, res, origin)
    keep = _far_from(xy, tried_xy, sep_m) & _far_from(xy, blacklist, black_radius_m)
    cand = cand[keep]
    if not len(cand):
        return None
    nv = visible_counts(state, cand, targets, k)
    ok = nv >= min(min_visible, len(targets))
    if not ok.any():
        return None
    good = ok & (nv >= good_frac * nv.max())
    gi = np.flatnonzero(good)
    dd = dist[cand[gi, 0], cand[gi, 1]]
    j = gi[int(np.argmin(dd))]
    return int(cand[j, 0]), int(cand[j, 1]), float(dist[cand[j, 0], cand[j, 1]]), int(nv[j])


def choose_frontier(state, dist, trav, res, min_size=4, gain_weight=0.05, reach_m=0.6,
                    blacklist=(), black_radius_m=0.6, origin=(0.0, 0.0), visited_radius_m=1.0,
                    attempts=(), max_attempts=1, sep_m=0.8, view_range_m=3.5, min_visible=3,
                    match_radius_m=0.5, info=None):
    """En iyi sinir hedefi. Donus: ((hedef_hucre, kume_boyu, puan) ya da None, gecerli kume sayisi).

    attempts: [((vx, vy), kume_hucreleri_xy (K, 2)), ...] daha once ulasilan / vazgecilen bakis
    noktalari ve o anda hedeflenen kumenin hucreleri (dunya koordinati). Kaydedilen hucrelerin en az
    yarisi hala bir sinira match_radius_m yakinsa deneme basarisizdir (kume temizlenmedi); bir kumenin
    hucrelerinin en az %30'u basarisiz bir denemenin kumesine match_radius_m yakinsa o deneme bu
    kumeye sayilir.
    Ayrica hucrelerinin en az yarisi kara listedeki (ulasilan / vazgecilen) ve bu kumenin kendi
    denemesi olmayan hedeflerin visited_radius_m yakinindaki kumeye 1 deneme daha sayilir (robot
    oradan gectigi halde kume duruyor); o noktalar da denenmis bakis noktasidir.
      deneme sayisi >= max_attempts          -> kume gozlenemez sayilir, atlanir
      1 <= deneme < max_attempts             -> yeniden deneme: choose_viewpoint (denenmislere sep_m uzak)
                                                aday yoksa kume gozlenemez sayilir
      deneme yok                             -> kumeye reach_m icinde min_visible hedef goren en kisa
                                                yollu hucre; yoksa genis bakis noktasi aramasi; o da
                                                yoksa (eski davranis) en kisa yollu hucre
    max_attempts=1 eski (yeniden denemesiz) davranistir. Kara liste (black_radius_m) her hedefe
    uygulanir: her ulasilan hedef cevresini kapattigi icin toplam hedef sayisi sinirlidir.
    info (dict) verilirse doldurulur: 'hedef' (secilen kume: hucreler_xy, deneme, tur, gorulen),
    'vazgecilen' [(merkez_xy, deneme, neden), ...].
    """
    fr = frontier_mask(state)
    cl = clusters(fr, min_size)
    if info is not None:
        info['hedef'] = None
        info['vazgecilen'] = []
    if not cl:
        return None, 0
    k = max(int(round(reach_m / res)), 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
    reachable = trav & np.isfinite(dist)
    best = None
    best_info = None
    n_valid = 0
    bl = np.asarray(blacklist, dtype=np.float64).reshape(-1, 2)
    # bir deneme ancak hedefledigi kume temizlenmediyse sayilir: kaydedilen hucrelerin en az yarisi hala
    # bir sinir hucresine match_radius_m yakin. Kume buyuk olcude temizlendiyse (orn. robot bir odaya
    # girdikce ilerleyen sinir) kalan / yeni sinir yeni bir is sayilir, deneme hakkini harcamaz.
    fr_near = footprint(state.shape, cells_to_world(np.argwhere(fr), res, origin), res, origin, match_radius_m)
    att = []
    for v, cxy in attempts:
        rc = world_to_cells(cxy, res, origin, state.shape)
        if len(rc) and fr_near[rc[:, 0], rc[:, 1]].mean() >= 0.5:
            att.append((np.asarray(v, dtype=np.float64), footprint(state.shape, cxy, res, origin, match_radius_m)))
    for cells in cl:
        cxy = cells_to_world(cells, res, origin)
        tried = [v for v, fp in att if fp[cells[:, 0], cells[:, 1]].mean() >= 0.3]
        n_att = len(tried)
        # kayitli denemelerin kendi bakis noktalari disindaki kara liste noktalari (baska kumeler icin
        # ulasilan hedefler): kumenin yarisi bunlara yakinsa robot oradan gecmis, kume yine durmus
        own = _far_from(bl, tried, 0.05) if len(bl) else np.zeros(0, dtype=bool)
        blo = bl[own]
        if blo.size:
            d2 = ((cxy[:, None, :] - blo[None, :, :]) ** 2).sum(axis=2)
            if (d2.min(axis=1) < visited_radius_m ** 2).mean() >= 0.5:
                n_att += 1
                tried += [p for p in blo[(d2 < visited_radius_m ** 2).any(axis=0)]]
        if n_att >= max_attempts:
            if info is not None:
                info['vazgecilen'].append((cxy.mean(axis=0), n_att, 'deneme hakki bitti'))
            continue
        targets = frontier_targets(state, cells)
        chosen = None
        kind = ''
        if n_att == 0:
            m = np.zeros(state.shape, dtype=np.uint8)
            m[cells[:, 0], cells[:, 1]] = 1
            near = cv2.dilate(m, kernel).astype(bool) & reachable
            cand = np.argwhere(near)
            if len(cand):
                xy = cells_to_world(cand, res, origin)
                cand = cand[_far_from(xy, bl, black_radius_m)]
            if len(cand):
                dd = dist[cand[:, 0], cand[:, 1]]
                order = np.argsort(dd, kind='stable')
                nv = visible_counts(state, cand[order], targets, max(int(round(view_range_m / res)), 1))
                hit = np.flatnonzero(nv >= max(min(min_visible, len(targets)), 1))
                if len(hit):
                    i = order[hit[0]]
                    chosen = (int(cand[i, 0]), int(cand[i, 1]), float(dd[i]), int(nv[hit[0]]))
                    kind = 'yakin'
            if chosen is None:
                chosen = choose_viewpoint(state, dist, reachable, res, cells, targets, (), sep_m,
                                          view_range_m, min_visible, origin, bl, black_radius_m)
                kind = 'bakis'
            if chosen is None and len(cand):
                i = order[0]
                chosen = (int(cand[i, 0]), int(cand[i, 1]), float(dd[i]), 0)
                kind = 'yedek'
        else:
            chosen = choose_viewpoint(state, dist, reachable, res, cells, targets, tried, sep_m,
                                      view_range_m, min_visible, origin, bl, black_radius_m)
            kind = 'tekrar'
            if chosen is None and info is not None:
                info['vazgecilen'].append((cxy.mean(axis=0), n_att, 'aday bakis noktasi kalmadi'))
        if chosen is None:
            continue
        n_valid += 1
        score = chosen[2] - gain_weight * len(cells)
        if best is None or score < best[2]:
            best = ((chosen[0], chosen[1]), len(cells), score)
            best_info = {'hucreler_xy': cxy, 'deneme': n_att + 1, 'tur': kind, 'gorulen': chosen[3],
                         'hedef_sayisi': int(len(targets))}
    if info is not None:
        info['hedef'] = best_info
    if best is None:
        return None, n_valid
    return best, n_valid
