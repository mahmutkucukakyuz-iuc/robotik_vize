"""Lazer dogrulama: /scan olcumlerini yerlesimden analitik isin atmayla bulunan gercek mesafelerle
karsilastirir (gurultusuzluk ve sensor dogrulugu kaniti). Poz /odom'dan (gercek poz).

  ros2 run rk6_mapping lazer_dogrula --ros-args -p tarama_sayisi:=20 -p use_sim_time:=true
Kayitli bir surusun (rosbag2) TUM taramalari icin ayni karsilastirma (ROS dugumu gerekmez):
  ros2 run rk6_mapping lazer_dogrula_bag --bag ~/rt_q2_bags/k5
"""
import math

import numpy as np
import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

from . import layout as L
from .grid import grazing_filter, mask_beams
from .paths import default_layout
from .pose_buffer import PoseBuffer, yaw_from_quat


def scan_errors(lay, pose, ranges, angle_min, angle_inc, range_min, range_max):
    x, y, th = pose
    r = np.asarray(ranges, dtype=np.float64)
    ang = th + angle_min + angle_inc * np.arange(r.size)
    truth = L.raycast(lay, x, y, ang)
    truth_in = np.where(truth < range_max, truth, np.inf)
    both = np.isfinite(r) & np.isfinite(truth_in)
    err = np.abs(r[both] - truth_in[both])
    inf_mismatch = int((np.isfinite(r) != np.isfinite(truth_in)).sum())
    return err, inf_mismatch, int(both.sum())


class ScanCheck(Node):
    def __init__(self):
        super().__init__('lazer_dogrula')
        self.declare_parameter('tarama_sayisi', 20)
        self.declare_parameter('ortam', default_layout())
        self.lay = L.load_layout(self.get_parameter('ortam').value)
        self.n = int(self.get_parameter('tarama_sayisi').value)
        self.poses = PoseBuffer()
        self.errs = []
        self.mism = 0
        self.rays = 0
        self.scans = 0
        self.prev = None
        self.max_diff_consecutive = 0.0
        self.create_subscription(Odometry, '/odom', self.on_odom, 200)
        self.create_subscription(LaserScan, '/scan', self.on_scan, qos_profile_sensor_data)
        self.pending = []
        self.thr = (5.0, 10.0, 15.0)
        self.ferrs = {}
        self.fremoved = {}
        self.idx_cnt = {}

    def on_odom(self, m):
        q = m.pose.pose.orientation
        self.poses.add(m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, m.pose.pose.position.x,
                       m.pose.pose.position.y, yaw_from_quat(q.x, q.y, q.z, q.w))
        keep = []
        for s in self.pending:
            t = s.header.stamp.sec + s.header.stamp.nanosec * 1e-9
            p = self.poses.interpolate(t)
            if p is None and t > (self.poses.latest_time() or 0):
                keep.append(s)
            elif p is not None:
                self.process(s, p)
        self.pending = keep

    def on_scan(self, s):
        if self.scans + len(self.pending) < self.n:
            self.pending.append(s)

    def process(self, s, p):
        e, mm, nb = scan_errors(self.lay, p, s.ranges, s.angle_min, s.angle_increment, s.range_min,
                                s.range_max)
        self.errs.append(e)
        self.amin, self.ainc = s.angle_min, s.angle_increment
        r_ = np.asarray(s.ranges, dtype=np.float64)
        tr_ = L.raycast(self.lay, p[0], p[1], p[2] + s.angle_min + s.angle_increment * np.arange(r_.size))
        with np.errstate(invalid='ignore'):
            for i in np.where(np.isfinite(r_) & np.isfinite(tr_) & (np.abs(r_ - tr_) > 0.5))[0]:
                self.idx_cnt[int(i)] = self.idx_cnt.get(int(i), 0) + 1
        for th in self.thr:
            rf = mask_beams(s.ranges, s.angle_min, s.angle_increment, [-135.0, -45.0, 45.0, 135.0])
            rf = grazing_filter(rf, s.angle_min, s.angle_increment, th)
            ef, _, _ = scan_errors(self.lay, p, rf, s.angle_min, s.angle_increment, s.range_min,
                                   s.range_max)
            self.ferrs.setdefault(th, []).append(ef)
            self.fremoved[th] = self.fremoved.get(th, 0) + int(np.isnan(rf).sum())
        self.mism += mm
        self.rays += len(s.ranges)
        r = np.asarray(s.ranges)
        if self.prev is not None:
            fin = np.isfinite(r) & np.isfinite(self.prev)
            if fin.any():
                self.max_diff_consecutive = max(self.max_diff_consecutive,
                                                float(np.abs(r[fin] - self.prev[fin]).max()))
        self.prev = r
        self.scans += 1

    def report(self):
        if not self.errs:
            print('hic tarama islenmedi (/scan ya da /odom yok)')
            return
        e = np.concatenate(self.errs)
        x, y, th = self.poses.interpolate(self.poses.latest_time())
        print(f'poz ({x:.3f}, {y:.3f}, {math.degrees(th):.1f} der), {self.scans} tarama, {self.rays} isin')
        print(f'mesafe hatasi |olcum - gercek|: ortalama {e.mean():.4f} m, medyan {np.median(e):.4f} m, '
              f'95. yuzdelik {np.percentile(e, 95):.4f} m, en buyuk {e.max():.4f} m (n={e.size})')
        print('hatasi > 0.5 m olan isinlar (indeks (aci der): sayi): '
              + ', '.join(f'#{i} ({math.degrees(self.amin + i * self.ainc):.2f}): {c}'
                          for i, c in sorted(self.idx_cnt.items(), key=lambda kv: -kv[1])[:8]))
        print(f'menzil disi/ici uyusmazligi (inf <-> sonlu): {self.mism} isin')
        print(f'ardisik taramalar arasi en buyuk fark: {self.max_diff_consecutive:.6f} m')
        for lim in (0.02, 0.05, 0.10, 0.50):
            print(f'  hata > {lim:.2f} m olan isin orani: {(e > lim).mean():.4f}')
        for th in self.thr:
            ef = np.concatenate(self.ferrs[th])
            print(f'ek maske (+-45, +-135 der) + siyirma filtresi {th:.0f} der: atilan isin {self.fremoved[th] / self.rays:.4f}, kalan hata '
                  f'ort {ef.mean():.4f} m, 95p {np.percentile(ef, 95):.4f} m, en buyuk {ef.max():.4f} m, '
                  f'>0.05 m {(ef > 0.05).mean():.4f}, >0.5 m {(ef > 0.5).mean():.4f}')


SEAM_DEG = (-135.0, -45.0, 45.0, 135.0)


def bag_stats(bag, lay, big=0.5, filt_deg=10.0):
    """Bag'deki her taramayi, tarama anina interpole edilmis /odom pozuyla analitik gercege karsilastirir."""
    from .bag_mapper import iter_bag, stamp_sec
    poses = PoseBuffer(max_age=30.0)
    pending = []
    st = {'tarama': 0, 'poz_yok': 0, 'karsilastirilan_isin': 0, 'buyuk': 0, 'buyuk_ek_yeri': 0,
          'filtre_karsilastirilan': 0, 'filtre_buyuk': 0, 'filtre_en_buyuk': 0.0, 'idx': {},
          'filtre_atilan': 0, 'isin': 0}
    seam_idx = None

    def process(s, p):
        nonlocal seam_idx
        r = np.asarray(s.ranges, dtype=np.float64)
        ang = p[2] + s.angle_min + s.angle_increment * np.arange(r.size)
        tr = L.raycast(lay, p[0], p[1], ang)
        tr = np.where(tr < s.range_max, tr, np.inf)
        if seam_idx is None:
            seam_idx = {int(round((math.radians(d) - s.angle_min) / s.angle_increment)) for d in SEAM_DEG}
        both = np.isfinite(r) & np.isfinite(tr)
        d = np.zeros(r.shape)
        d[both] = np.abs(r[both] - tr[both])
        bad = np.where(d > big)[0]
        st['tarama'] += 1
        st['isin'] += r.size
        st['karsilastirilan_isin'] += int(both.sum())
        st['buyuk'] += int(bad.size)
        st['buyuk_ek_yeri'] += int(sum(1 for i in bad if int(i) in seam_idx))
        for i in bad:
            st['idx'][int(i)] = st['idx'].get(int(i), 0) + 1
        rf = mask_beams(s.ranges, s.angle_min, s.angle_increment, list(SEAM_DEG))
        rf = grazing_filter(rf, s.angle_min, s.angle_increment, filt_deg)
        rf = np.asarray(rf, dtype=np.float64)
        st['filtre_atilan'] += int(np.isnan(rf).sum())
        bf = np.isfinite(rf) & np.isfinite(tr)
        ef = np.abs(rf[bf] - tr[bf])
        st['filtre_karsilastirilan'] += int(bf.sum())
        st['filtre_buyuk'] += int((ef > big).sum())
        if ef.size:
            st['filtre_en_buyuk'] = max(st['filtre_en_buyuk'], float(ef.max()))

    for topic, m in iter_bag(bag):
        if topic == '/odom':
            q = m.pose.pose.orientation
            poses.add(stamp_sec(m.header.stamp), m.pose.pose.position.x, m.pose.pose.position.y,
                      yaw_from_quat(q.x, q.y, q.z, q.w))
            keep = []
            for s in pending:
                t = stamp_sec(s.header.stamp)
                p = poses.interpolate(t)
                if p is not None:
                    process(s, p)
                elif t > (poses.latest_time() or 0):
                    keep.append(s)
                else:
                    st['poz_yok'] += 1
            pending = keep
        else:
            pending.append(m)
    st['poz_yok'] += len(pending)
    st['ek_yeri_indeksleri'] = sorted(seam_idx or [])
    return st


def main_bag(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='Bag icindeki tum taramalar icin lazer dogrulugu')
    ap.add_argument('--bag', required=True)
    ap.add_argument('--ortam', default=default_layout())
    ap.add_argument('--esik', type=float, default=0.5, help='buyuk hata esigi [m]')
    ap.add_argument('--filtre', type=float, default=10.0, help='siyirma filtresi esigi [der]')
    a = ap.parse_args(argv)
    st = bag_stats(a.bag, L.load_layout(a.ortam), a.esik, a.filtre)
    print(f"bag {a.bag}: islenen tarama {st['tarama']} (pozu bulunamayan {st['poz_yok']}), "
          f"isin {st['isin']}, iki tarafi da sonlu karsilastirilan {st['karsilastirilan_isin']}")
    print(f"ham: hatasi > {a.esik} m olan {st['buyuk']} "
          f"({st['buyuk'] / max(st['karsilastirilan_isin'], 1):.5f}); bunlarin {st['buyuk_ek_yeri']}'i "
          f"ek-yeri isinlarinda {st['ek_yeri_indeksleri']} "
          f"(oran {st['buyuk_ek_yeri'] / max(st['buyuk'], 1):.4f})")
    top = sorted(st['idx'].items(), key=lambda kv: -kv[1])[:8]
    print('en cok hata veren isinlar (indeks: sayi): ' + ', '.join(f'#{i}: {c}' for i, c in top))
    print(f"ek-yeri maskesi + siyirma filtresi {a.filtre:.0f} der: atilan isin {st['filtre_atilan']} "
          f"({st['filtre_atilan'] / max(st['isin'], 1):.4f}); kalan hatasi > {a.esik} m olan "
          f"{st['filtre_buyuk']} ({st['filtre_buyuk'] / max(st['filtre_karsilastirilan'], 1):.5f}), "
          f"en buyuk kalan hata {st['filtre_en_buyuk']:.3f} m")


def main():
    rclpy.init()
    n = ScanCheck()
    try:
        while rclpy.ok() and n.scans < n.n:
            rclpy.spin_once(n, timeout_sec=0.5)
        n.report()
    finally:
        n.destroy_node()
        rclpy.try_shutdown()
