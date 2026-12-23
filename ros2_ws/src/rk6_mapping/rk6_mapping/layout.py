"""Ortam yerlesim tanimi (config/ortam.yaml): okuma, Gazebo SDF uretimi ve gercek izgara.

Gazebo dunyasi ile gercek (ground-truth) doluluk izgarasi ayni tanimdan uretilir. ROS gerektirmez.

Gercek izgara etiketleri (GT_*):
  GT_OCC     : hucre karesi bir duvar/engel ile kesisiyor (alan ortusmesi > 0)
  GT_FREE    : engelsiz ve robotun baslangic hucresinden 4-komsulukla ulasilabilir (bina ici bos alan)
  GT_OUTSIDE : engelsiz ama ulasilamaz (bina disi ya da kapali bosluk) -> degerlendirme disi
GT_VISIBLE_OCC maskesi: bir GT_FREE hucresine 8-komsu olan dolu hucreler (lazerin gorebilecegi
yuzeyler). Duvar ve engel icleri hicbir zaman gorulemez; dolu-recall bu maskeye gore hesaplanir.
"""
from collections import deque
from dataclasses import dataclass, field
import math

import numpy as np
import yaml

GT_FREE = 0
GT_OCC = 1
GT_OUTSIDE = 2

_EPS = 1e-9


@dataclass
class Layout:
    dunya_adi: str
    duvar_kalinligi: float
    duvar_yuksekligi: float
    duvarlar: list            # [x1, y1, x2, y2]
    kutular: list             # [cx, cy, sx, sy, h]
    silindirler: list         # [cx, cy, r, h]
    robot_baslangic: list     # [x, y, yaw]
    harita_origin: list       # [x, y]
    harita_genislik: float
    harita_yukseklik: float
    kaynak: str = field(default='')

    def wall_boxes(self):
        """Duvar orta cizgilerini eksene paralel kutulara cevirir: [(xmin, ymin, xmax, ymax), ...]"""
        t = self.duvar_kalinligi / 2.0
        out = []
        for x1, y1, x2, y2 in self.duvarlar:
            if abs(x1 - x2) > 1e-12 and abs(y1 - y2) > 1e-12:
                raise ValueError(f'duvar eksene paralel degil: {[x1, y1, x2, y2]}')
            out.append((min(x1, x2) - t, min(y1, y2) - t, max(x1, x2) + t, max(y1, y2) + t))
        return out

    def obstacle_boxes(self):
        return [(cx - sx / 2, cy - sy / 2, cx + sx / 2, cy + sy / 2) for cx, cy, sx, sy, _h in self.kutular]

    def all_boxes(self):
        return self.wall_boxes() + self.obstacle_boxes()


def load_layout(path):
    with open(path, encoding='utf-8') as f:
        d = yaml.safe_load(f)
    h = d['harita']
    return Layout(dunya_adi=d['dunya_adi'], duvar_kalinligi=float(d['duvar_kalinligi']),
                  duvar_yuksekligi=float(d['duvar_yuksekligi']),
                  duvarlar=[[float(v) for v in w] for w in d['duvarlar']],
                  kutular=[[float(v) for v in b] for b in d.get('kutular', [])],
                  silindirler=[[float(v) for v in c] for c in d.get('silindirler', [])],
                  robot_baslangic=[float(v) for v in d['robot_baslangic']],
                  harita_origin=[float(v) for v in h['origin']],
                  harita_genislik=float(h['genislik']), harita_yukseklik=float(h['yukseklik']),
                  kaynak=path)


# ----------------------------------------------------------------------------- gercek izgara

def grid_shape(layout, resolution):
    w = int(round(layout.harita_genislik / resolution))
    h = int(round(layout.harita_yukseklik / resolution))
    return h, w


def ground_truth(layout, resolution, origin=None, shape=None):
    """Gercek izgarayi (satir = y, sutun = x; satir 0 en altta, OccupancyGrid ile ayni) uretir.

    Donus: (labels[h, w] uint8, visible_occ[h, w] bool)
    """
    ox, oy = origin if origin is not None else layout.harita_origin
    h, w = shape if shape is not None else grid_shape(layout, resolution)
    occ = np.zeros((h, w), dtype=bool)
    res = resolution

    def idx_range(lo, hi, o, n):
        # [lo, hi] ile acik kesisen hucreler: hucre i araligi [o + i*res, o + (i+1)*res]
        i0 = int(math.floor((lo - o) / res + _EPS))
        i1 = int(math.ceil((hi - o) / res - _EPS)) - 1
        return max(i0, 0), min(i1, n - 1)

    for xmin, ymin, xmax, ymax in layout.all_boxes():
        c0, c1 = idx_range(xmin, xmax, ox, w)
        r0, r1 = idx_range(ymin, ymax, oy, h)
        if c0 <= c1 and r0 <= r1:
            occ[r0:r1 + 1, c0:c1 + 1] = True

    if layout.silindirler:
        xs0 = ox + np.arange(w) * res
        ys0 = oy + np.arange(h) * res
        for cx, cy, r, _h in layout.silindirler:
            # hucre karesinin daireye en yakin noktasi
            nx = np.clip(cx, xs0, xs0 + res)
            ny = np.clip(cy, ys0, ys0 + res)
            d2 = (ny[:, None] - cy) ** 2 + (nx[None, :] - cx) ** 2
            occ |= d2 < (r * r - _EPS)

    labels = np.full((h, w), GT_OUTSIDE, dtype=np.uint8)
    labels[occ] = GT_OCC
    sx, sy = layout.robot_baslangic[0], layout.robot_baslangic[1]
    c = int(math.floor((sx - ox) / res))
    r = int(math.floor((sy - oy) / res))
    if not (0 <= r < h and 0 <= c < w) or occ[r, c]:
        raise ValueError('robot baslangici harita disinda ya da bir engelin icinde')
    labels[r, c] = GT_FREE
    q = deque([(r, c)])
    while q:
        rr, cc = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            r2, c2 = rr + dr, cc + dc
            if 0 <= r2 < h and 0 <= c2 < w and labels[r2, c2] == GT_OUTSIDE:
                labels[r2, c2] = GT_FREE
                q.append((r2, c2))

    free = labels == GT_FREE
    near_free = np.zeros_like(free)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            near_free |= _shift(free, dr, dc)
    visible_occ = occ & near_free
    return labels, visible_occ


def occupancy_fraction(layout, resolution, origin=None, shape=None, ss=10):
    """Her hucrenin engellerle kaplanan alan orani [0, 1] (ss x ss alt ornekle yaklasik).

    Gercek izgara 'ortusme > 0 ise dolu' kuralini kullandigi icin dolu hucrelerin bir kismi
    yalniz kismen doludur; bu oran, dolu-recall'un kisminin bu hucrelerden geldigini ayirmak icin.
    """
    ox, oy = origin if origin is not None else layout.harita_origin
    h, w = shape if shape is not None else grid_shape(layout, resolution)
    step = resolution / ss
    xs = ox + (np.arange(w * ss) + 0.5) * step
    ys = oy + (np.arange(h * ss) + 0.5) * step
    occ = np.zeros((h * ss, w * ss), dtype=bool)
    for xmin, ymin, xmax, ymax in layout.all_boxes():
        mx = (xs > xmin) & (xs < xmax)
        my = (ys > ymin) & (ys < ymax)
        if mx.any() and my.any():
            occ[np.ix_(my, mx)] = True
    for cx, cy, r, _h in layout.silindirler:
        mx = np.nonzero(np.abs(xs - cx) < r)[0]
        my = np.nonzero(np.abs(ys - cy) < r)[0]
        if mx.size and my.size:
            d2 = (ys[my][:, None] - cy) ** 2 + (xs[mx][None, :] - cx) ** 2
            occ[np.ix_(my, mx)] |= d2 < r * r
    return occ.reshape(h, ss, w, ss).mean(axis=(1, 3))


def _shift(a, dr, dc):
    """a'yi (dr, dc) kadar kaydirir; disari tasanlar False."""
    out = np.zeros_like(a)
    h, w = a.shape
    rs = slice(max(dr, 0), h + min(dr, 0))
    rd = slice(max(-dr, 0), h + min(-dr, 0))
    cs = slice(max(dc, 0), w + min(dc, 0))
    cd = slice(max(-dc, 0), w + min(-dc, 0))
    out[rd, cd] = a[rs, cs]
    return out


def boundary_faces(layout):
    """Tum engel yuzey koordinatlari (x listesi, y listesi); hucre siniri kontrolu icin."""
    xs, ys = [], []
    for xmin, ymin, xmax, ymax in layout.all_boxes():
        xs += [xmin, xmax]
        ys += [ymin, ymax]
    return xs, ys


def faces_on_cell_boundary(layout, resolution):
    """Hucre sinirina tam denk gelen yuzeyler (yuvarlama belirsizligi yaratir)."""
    ox, oy = layout.harita_origin
    xs, ys = boundary_faces(layout)
    bad = []
    for v, o, ax in [(x, ox, 'x') for x in xs] + [(y, oy, 'y') for y in ys]:
        k = (v - o) / resolution
        if abs(k - round(k)) < 1e-6:
            bad.append((ax, v))
    return bad


def raycast(layout, x, y, angles, max_range=np.inf):
    """Yerlesime analitik isin atma: (x, y)'den verilen acilarda ilk engele mesafe (yoksa inf).

    Lazer olcumlerini gercek geometriyle karsilastirmak icin (sensor dogrulugu testi).
    """
    a = np.asarray(angles, dtype=np.float64)
    dx, dy = np.cos(a), np.sin(a)
    best = np.full(a.shape, np.inf)
    with np.errstate(divide='ignore', invalid='ignore'):
        for xmin, ymin, xmax, ymax in layout.all_boxes():
            tx1, tx2 = (xmin - x) / dx, (xmax - x) / dx
            ty1, ty2 = (ymin - y) / dy, (ymax - y) / dy
            tmin = np.maximum(np.minimum(tx1, tx2), np.minimum(ty1, ty2))
            tmax = np.minimum(np.maximum(tx1, tx2), np.maximum(ty1, ty2))
            ok = (tmax >= tmin) & (tmin > 0)
            best = np.where(ok & (tmin < best), tmin, best)
        for cx, cy, r, _h in layout.silindirler:
            fx, fy = x - cx, y - cy
            b = fx * dx + fy * dy
            c = fx * fx + fy * fy - r * r
            disc = b * b - c
            t = -b - np.sqrt(np.where(disc >= 0, disc, np.nan))
            ok = (disc >= 0) & (t > 0)
            best = np.where(ok & (t < best), t, best)
    best[best > max_range] = np.inf
    return best


# ----------------------------------------------------------------------------- SDF uretimi

def _box_model(name, cx, cy, sx, sy, h, color):
    col = ' '.join(f'{c:.2f}' for c in color)
    return f"""
    <model name="{name}">
      <static>true</static>
      <pose>{cx:.4f} {cy:.4f} {h / 2:.4f} 0 0 0</pose>
      <link name="link">
        <collision name="collision"><geometry><box><size>{sx:.4f} {sy:.4f} {h:.4f}</size></box></geometry></collision>
        <visual name="visual">
          <geometry><box><size>{sx:.4f} {sy:.4f} {h:.4f}</size></box></geometry>
          <material><ambient>{col} 1</ambient><diffuse>{col} 1</diffuse></material>
        </visual>
      </link>
    </model>"""


def _cyl_model(name, cx, cy, r, h, color):
    col = ' '.join(f'{c:.2f}' for c in color)
    return f"""
    <model name="{name}">
      <static>true</static>
      <pose>{cx:.4f} {cy:.4f} {h / 2:.4f} 0 0 0</pose>
      <link name="link">
        <collision name="collision"><geometry><cylinder><radius>{r:.4f}</radius><length>{h:.4f}</length></cylinder></geometry></collision>
        <visual name="visual">
          <geometry><cylinder><radius>{r:.4f}</radius><length>{h:.4f}</length></cylinder></geometry>
          <material><ambient>{col} 1</ambient><diffuse>{col} 1</diffuse></material>
        </visual>
      </link>
    </model>"""


def generate_sdf(layout):
    """Yerlesim tanimindan Gazebo Jetty dunya SDF metnini uretir."""
    parts = []
    H = layout.duvar_yuksekligi
    for i, (xmin, ymin, xmax, ymax) in enumerate(layout.wall_boxes()):
        parts.append(_box_model(f'duvar_{i:02d}', (xmin + xmax) / 2, (ymin + ymax) / 2,
                                xmax - xmin, ymax - ymin, H, (0.75, 0.72, 0.65)))
    for i, (cx, cy, sx, sy, h) in enumerate(layout.kutular):
        parts.append(_box_model(f'kutu_{i:02d}', cx, cy, sx, sy, h, (0.55, 0.35, 0.2)))
    for i, (cx, cy, r, h) in enumerate(layout.silindirler):
        parts.append(_cyl_model(f'silindir_{i:02d}', cx, cy, r, h, (0.2, 0.4, 0.75)))
    body = ''.join(parts)
    return f"""<?xml version="1.0" ?>
<!-- OTOMATIK URETILDI: rk6_mapping/config/ortam.yaml -> ros2 run rk6_mapping dunya_uret
     Elle degistirmeyin; yerlesimi ortam.yaml'da degistirip yeniden uretin.
     Soru 2 haritalama dunyasi: 5 oda + koridor + kutu/silindir engeller, tamami statik.
     Kaynak: kendi uretimimiz. -->
<sdf version="1.10">
  <world name="{layout.dunya_adi}">
    <physics name="1ms" type="ignored">
      <max_step_size>0.001</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>

    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
      <render_engine>ogre2</render_engine>
    </plugin>

    <gravity>0 0 -9.81</gravity>

    <light type="directional" name="sun">
      <cast_shadows>true</cast_shadows>
      <pose>7 5 15 0 0 0</pose>
      <diffuse>0.85 0.85 0.85 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
      <direction>-0.4 0.2 -0.9</direction>
    </light>

    <model name="ground_plane">
      <static>true</static>
      <link name="link">
        <collision name="collision">
          <geometry><plane><normal>0 0 1</normal><size>40 40</size></plane></geometry>
        </collision>
        <visual name="visual">
          <geometry><plane><normal>0 0 1</normal><size>40 40</size></plane></geometry>
          <material><ambient>0.85 0.85 0.85 1</ambient><diffuse>0.85 0.85 0.85 1</diffuse></material>
        </visual>
      </link>
    </model>
{body}
  </world>
</sdf>
"""


# ----------------------------------------------------------------------------- ortam goruntusu

def render_layout_png(layout, path, title='Soru 2 ortami (ustten gorunum)'):
    """Yerlesimi ustten cizer (matplotlib, ekransiz)."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Rectangle

    fig, ax = plt.subplots(figsize=(9, 6.8), dpi=150)
    for xmin, ymin, xmax, ymax in layout.wall_boxes():
        ax.add_patch(Rectangle((xmin, ymin), xmax - xmin, ymax - ymin, color='#555555'))
    for xmin, ymin, xmax, ymax in layout.obstacle_boxes():
        ax.add_patch(Rectangle((xmin, ymin), xmax - xmin, ymax - ymin, color='#a0632e'))
    for cx, cy, r, _h in layout.silindirler:
        ax.add_patch(Circle((cx, cy), r, color='#3366bb'))
    x, y, yaw = layout.robot_baslangic
    ax.add_patch(Circle((x, y), 0.18, fill=False, ec='#cc2222', lw=1.5))
    ax.arrow(x, y, 0.35 * math.cos(yaw), 0.35 * math.sin(yaw), head_width=0.12, color='#cc2222')
    for name, (tx, ty) in {'A': (3.0, 2.0), 'B': (10.0, 3.0), 'C': (2.5, 7.5), 'D': (7.2, 9.3),
                           'E': (11.8, 7.2), 'koridor': (4.3, 5.0)}.items():
        ax.text(tx, ty, name, ha='center', va='center', fontsize=11, color='#222222')
    ox, oy = layout.harita_origin
    ax.set_xlim(ox, ox + layout.harita_genislik)
    ax.set_ylim(oy, oy + layout.harita_yukseklik)
    ax.set_aspect('equal')
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    ax.set_title(title)
    ax.grid(True, lw=0.3, alpha=0.5)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
