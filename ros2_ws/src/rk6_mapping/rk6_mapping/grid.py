"""Log-odds doluluk izgarasi ve Bresenham isin izleme (ROS gerektirmez, numpy).

Hucre guncelleme yontemi (her lazer taramasi icin):
  1. Lazerin dunya pozu (x, y, yaw) tarama zaman damgasindaki robot pozundan bulunur.
  2. Her isin (beam_step ile alt orneklenmis) icin uc nokta hesaplanir:
       gecerli donus (range_min <= r < range_max ve r <= max_range): uc nokta = engel (HIT)
       inf / r >= range_max / r > max_range: isin max_range'e kadar bos, uc hucre dolu DEGIL
       nan, -inf, r < range_min: isin atlanir
  3. Lazer hucresinden uc hucreye Bresenham cizgisi: uc haric tum hucreler "bos" gozlemi,
     HIT ise uc hucre "dolu" gozlemi.
  4. Ayni taramada bir hucre en fazla bir kez guncellenir; o taramada dolu gozlenen hucre
     bos guncellemesi almaz (sıyirarak gecen komsu isinlar duvari asindirmasin).
  5. Log-odds: L += l_occ (dolu) ya da L += l_free (bos), sonra L, [l_min, l_max] araligina
     sinirlanir (clamp: harita degisime kapanmaz, tek hatali gozlem kalici olmaz).
  6. Yayin: p = 1 / (1 + exp(-L)), deger = round(100 p). Hic gozlenmemis hucre -1 (bilinmeyen);
     bu ayri bir "observed" maskesiyle tutulur (L == 0 bilinmeyen demek degildir).
"""
import math

import numpy as np


def bresenham(x0, y0, x1, y1):
    """Tamsayi Bresenham cizgisi (tum oktantlar). (x0, y0) ve (x1, y1) dahil hucre listesi."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    cells = []
    while True:
        cells.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return cells
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def bresenham_batch(x0, y0, x1, y1):
    """Ayni baslangictan cok sayida Bresenham cizgisi; bresenham() ile adim adim ayni algoritma.

    x0, y0: baslangic hucresi (tamsayi). x1, y1: uc hucre dizileri (int).
    Donus: (xs, ys, ray, last) duz diziler; ray = isin indisi, last = uc hucre mi.
    """
    x1 = np.asarray(x1, dtype=np.int64)
    y1 = np.asarray(y1, dtype=np.int64)
    n = x1.size
    dx = np.abs(x1 - x0)
    dy = -np.abs(y1 - y0)
    sx = np.where(x0 < x1, 1, -1)
    sy = np.where(y0 < y1, 1, -1)
    err = dx + dy
    steps = np.maximum(dx, -dy)          # hucre sayisi = steps + 1
    x = np.full(n, x0, dtype=np.int64)
    y = np.full(n, y0, dtype=np.int64)
    ray_ids = np.arange(n)
    out_x, out_y, out_r, out_last = [], [], [], []
    kmax = int(steps.max()) if n else -1
    for k in range(kmax + 1):
        act = steps >= k
        out_x.append(x[act])
        out_y.append(y[act])
        out_r.append(ray_ids[act])
        out_last.append(steps[act] == k)
        e2 = 2 * err
        mx = act & (e2 >= dy)
        err = np.where(mx, err + dy, err)
        x = np.where(mx, x + sx, x)
        my = act & (e2 <= dx)
        err = np.where(my, err + dx, err)
        y = np.where(my, y + sy, y)
    if not out_x:
        e = np.zeros(0, dtype=np.int64)
        return e, e, e, np.zeros(0, dtype=bool)
    return (np.concatenate(out_x), np.concatenate(out_y), np.concatenate(out_r),
            np.concatenate(out_last))


def mask_beams(ranges, angle_min, angle_increment, angles_deg):
    """Verilen acilara (sensor cercevesi, derece) en yakin isinlari NaN yapar (atlanir).

    gpu_lidar 360 derecelik taramayi 4 adet 90 derecelik kamerayla olusturuyor; kamera eklerine
    denk gelen +-45 ve +-135 derecelik isinlar olculen veride sistematik olarak hatali (bkz.
    rapor/sonuclar/soru2_lazer_dogrulama.md). Bu isinlar haritalamada kullanilmaz.
    """
    r = np.asarray(ranges, dtype=np.float64).copy()
    if not len(angles_deg) or r.size == 0 or angle_increment == 0:
        return r
    for deg in angles_deg:
        i = int(round((math.radians(deg) - angle_min) / angle_increment))
        if 0 <= i < r.size and abs(angle_min + i * angle_increment - math.radians(deg)) <= abs(angle_increment):
            r[i] = np.nan
    return r


def grazing_filter(ranges, angle_min, angle_increment, min_incidence_deg):
    """Siyirma acisi / karisik piksel filtresi (laser_filters ScanShadowsFilter benzeri).

    Her isin icin yuzey yonu komsu uc noktalardan tek tarafli tahmin edilir (p_i - p_{i-1} ve
    p_{i+1} - p_i). Isin dogrultusuyla yuzey arasindaki acinin sinusu iki taraf icin de
    sin(min_incidence) altindaysa (yuzey isina neredeyse paralel: cok siyirma acili duvar ya da
    iki yuzey arasinda kalan 'karisik piksel') o donus NaN yapilir (o isin atlanir).
    Sonsuz / gecersiz donuslerin komsu oldugu taraf degerlendirilmez.
    """
    r = np.asarray(ranges, dtype=np.float64).copy()
    if min_incidence_deg <= 0 or r.size < 3:
        return r
    a = angle_min + angle_increment * np.arange(r.size)
    fin = np.isfinite(r)
    rr = np.where(fin, r, np.nan)
    x = rr * np.cos(a)
    y = rr * np.sin(a)
    ux, uy = np.cos(a), np.sin(a)

    def side_sin(ux_, uy_, dx, dy):
        n = np.hypot(dx, dy)
        with np.errstate(invalid='ignore', divide='ignore'):
            s = np.abs(ux_ * dy - uy_ * dx) / n
        return np.where(np.isfinite(s), s, -1.0)   # degerlendirilemeyen taraf: -1

    dx = x[1:] - x[:-1]
    dy = y[1:] - y[:-1]
    s_prev = np.full(r.size, -1.0)
    s_next = np.full(r.size, -1.0)
    s_prev[1:] = side_sin(ux[1:], uy[1:], dx, dy)      # p_i - p_{i-1}, isin i dogrultusu
    s_next[:-1] = side_sin(ux[:-1], uy[:-1], dx, dy)   # p_{i+1} - p_i, isin i dogrultusu
    best = np.maximum(s_prev, s_next)
    thr = math.sin(math.radians(min_incidence_deg))
    bad = fin & (best >= 0) & (best < thr)
    r[bad] = np.nan
    return r


def prob_to_logodds(p):
    return math.log(p / (1.0 - p))


def logodds_to_prob(L):
    return 1.0 / (1.0 + np.exp(-L))


class LogOddsGrid:
    """2B log-odds doluluk izgarasi. Dizi duzeni OccupancyGrid ile ayni: [satir=y, sutun=x],
    satir 0 haritanin en altinda (origin_y)."""

    def __init__(self, width_m, height_m, resolution, origin_x, origin_y,
                 l_occ=0.85, l_free=-0.4, l_min=-2.0, l_max=3.5):
        self.resolution = float(resolution)
        self.origin_x = float(origin_x)
        self.origin_y = float(origin_y)
        self.width = int(round(width_m / resolution))
        self.height = int(round(height_m / resolution))
        self.l_occ = float(l_occ)
        self.l_free = float(l_free)
        self.l_min = float(l_min)
        self.l_max = float(l_max)
        if not (self.l_occ > 0 and self.l_free < 0 and self.l_min < 0 < self.l_max):
            raise ValueError('l_occ > 0, l_free < 0, l_min < 0 < l_max olmali')
        self.L = np.zeros((self.height, self.width), dtype=np.float32)
        self.observed = np.zeros((self.height, self.width), dtype=bool)
        self.scans = 0

    def world_to_cell(self, x, y):
        cx = np.floor((np.asarray(x) - self.origin_x) / self.resolution).astype(np.int64)
        cy = np.floor((np.asarray(y) - self.origin_y) / self.resolution).astype(np.int64)
        return cx, cy

    def integrate_scan(self, pose, ranges, angle_min, angle_increment, range_min, range_max,
                       max_range=None, beam_step=1):
        """Tek taramayi isler. pose: lazerin dunya pozu (x, y, yaw). Donus: (n_hit, n_free_ray)."""
        lx, ly, lyaw = pose
        r = np.asarray(ranges, dtype=np.float64)
        idx = np.arange(r.size)[::max(int(beam_step), 1)]
        r = r[idx]
        ang = lyaw + angle_min + angle_increment * idx
        lim = range_max if max_range is None or max_range <= 0 else min(range_max, max_range)

        pos_inf = np.isposinf(r)
        finite = np.isfinite(r)
        usable = (finite & (r >= range_min)) | pos_inf
        hit = finite & (r >= range_min) & (r < range_max) & (r <= lim)
        length = np.where(hit, r, lim)
        ang = ang[usable]
        length = length[usable]
        hit = hit[usable]
        if ang.size == 0:
            self.scans += 1
            return 0, 0

        ex = lx + length * np.cos(ang)
        ey = ly + length * np.sin(ang)
        sx, sy = self.world_to_cell(lx, ly)
        cx, cy = self.world_to_cell(ex, ey)
        xs, ys, ray, last = bresenham_batch(int(sx), int(sy), cx, cy)

        occ_mask = last & hit[ray]
        free_mask = ~occ_mask
        inb = (xs >= 0) & (xs < self.width) & (ys >= 0) & (ys < self.height)
        flat = ys * self.width + xs
        occ_idx = np.unique(flat[occ_mask & inb])
        free_idx = np.unique(flat[free_mask & inb])
        free_idx = np.setdiff1d(free_idx, occ_idx, assume_unique=True)

        Lf = self.L.reshape(-1)
        Lf[free_idx] += self.l_free
        Lf[occ_idx] += self.l_occ
        touched = np.concatenate([free_idx, occ_idx])
        Lf[touched] = np.clip(Lf[touched], self.l_min, self.l_max)
        self.observed.reshape(-1)[touched] = True
        self.scans += 1
        return int(hit.sum()), int((~hit).sum())

    def to_occupancy(self):
        """int8 dizi: -1 bilinmeyen, 0..100 doluluk olasiligi (yuzde)."""
        out = np.rint(logodds_to_prob(self.L) * 100.0).astype(np.int8)
        out[~self.observed] = -1
        return out
