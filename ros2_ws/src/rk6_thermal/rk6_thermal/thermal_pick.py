#!/usr/bin/env python3
"""thermal_pick: insan eli gibi "dokun, hisset, tepki ver". Nesnenin sicakligini parmak ucu
sicaklik sensorleriyle (fingertip_thermometer, iki parmak) dokunarak olcer, 5 kademeye siniflar ve
kademeye gore tepki verir.

Her nesne icin:
  1. gripper ac, nesnenin ustune git (sensor uzakta: yalnizca oda sicakligi)
  2. parmaklar acik halde nesnenin iki yanina in (pad ile kup arasi ~8.5 mm): near_s boyunca
     bekle; yakin alan okumasi kaydedilir (elini bardaga yaklastirmak gibi; karar icin kullanilmaz)
  3. dokun: gripper'i kapat. Iki parmak da temas edince okumanin oturmasini bekle (degisim hizi
     settle_rate'in altinda, en az touch_min_s, en fazla touch_max_s; hepsi SIMULASYON zamani)
  4. kademe = levels.classify(oturan okuma, level_edges_c)
  5. tepki (config/sicaklik_kademeleri.yaml, varsayim):
       reddet -> hemen birak, eli cek (kol yukari), uyari
       al     -> nesne kaldirilir, kademenin bolgesine birakilir; level_speed ile tasima hizi
Sonda home'a doner ve sonuc tablosunu ~/rk6_results/thermal_<tarih>.csv/.md olarak kaydeder.

Parametreler (ortak hareket parametreleri icin bkz. rk6_manipulation/manipulator.py):
  objects        [x, y, yaw_deg, ...]  nesne konumlari (varsayilan: rk6_thermal_world.sdf)
  object_names   nesne adlari (tablo icin)
  objects_true_c dunya dosyasindaki gercek sicakliklar [C]; YALNIZCA rapor tablosu icin,
                 karar olculen degerle verilir
  survey_only    true ise dokunup olcer, sonra birakir; hicbir nesneyi tasimaz (dogrulama turu)
  near_s (2.0 s)       parmaklar nesnenin yaninda bekleme suresi
  touch_min_s (1.0 s), touch_max_s (8.0 s), settle_rate (0.15 C/s), settle_window_s (0.5 s)
"""
import csv
import json
import math
import os
import threading
import time
from datetime import datetime

import cv2
import numpy as np
import rclpy
from sensor_msgs.msg import Temperature
from std_msgs.msg import Bool, String

from rk6_manipulation.manipulator import Manipulator, run_node
from rk6_thermal.levels import check_edges, classify

# Kademe renkleri (BGR), soguktan sicaga
LEVEL_COLORS = [(255, 200, 120), (230, 120, 30), (150, 150, 150), (30, 140, 255), (20, 20, 220)]


class ThermalPick(Manipulator):
    def __init__(self):
        super().__init__('thermal_pick')
        p = self.declare_parameter
        self.names = list(p('level_names', ['cok_soguk', 'soguk', 'ilik', 'sicak', 'cok_sicak']).value)
        n = len(self.names)
        self.labels = list(p('level_labels', [s.upper() for s in self.names]).value)
        self.edges = check_edges(p('level_edges_c', [0.0, 15.0, 30.0, 50.0]).value, n)
        self.actions = list(p('level_actions', ['reddet', 'al', 'al', 'al', 'reddet']).value)
        self.level_zones = list(p('level_zones', ['', 'soguk', 'normal', 'sicak', '']).value)
        self.level_speed = [float(v) for v in p('level_speed', [1.0, 1.0, 1.0, 1.6, 1.0]).value]
        for name, lst in (('level_labels', self.labels), ('level_actions', self.actions),
                          ('level_zones', self.level_zones), ('level_speed', self.level_speed)):
            if len(lst) != n:
                raise ValueError(f'{name} {n} eleman olmali')
        self.zones = {}
        for z in set(self.level_zones) - {''}:
            flat = list(p(f'zone_{z}', [0.23, 0.0]).value)
            self.zones[z] = [tuple(flat[i:i + 2]) for i in range(0, len(flat) - 1, 2)]
        self.zone_used = {z: 0 for z in self.zones}

        objs = list(p('objects', [-0.0521, -0.2954, 0.0, 0.15, -0.2598, 0.0, 0.2819, -0.1026, 0.0,
                                  0.2819, 0.1026, 0.0, 0.15, 0.2598, 0.0, -0.0521, 0.2954, 0.0]).value)
        self.objects = [tuple(objs[i:i + 3]) for i in range(0, len(objs) - 2, 3)]
        self.obj_names = list(p('object_names', ['buz', 'icecek', 'oda', 'sinir', 'kahve', 'ocak']).value)
        self.obj_true = [float(v) for v in p('objects_true_c', [-18.0, 6.0, 24.0, 31.0, 42.0, 85.0]).value]
        self.survey_only = bool(p('survey_only', False).value)
        self.near_s = float(p('near_s', 2.0).value)
        self.touch_min_s = float(p('touch_min_s', 1.0).value)
        self.touch_max_s = float(p('touch_max_s', 8.0).value)
        self.settle_rate = float(p('settle_rate', 0.15).value)
        self.settle_window_s = float(p('settle_window_s', 0.5).value)

        self.t_lock = threading.Lock()
        self.readings = []      # (sim zamani s, C)
        self.last_temp = None
        self.last_level = None
        self.contact = False
        self.create_subscription(Temperature, '/gripper_temperature', self.on_temp, 10)
        self.create_subscription(Bool, '/gripper_contact', self.on_contact, 10)
        self.tip_state = {}
        self.create_subscription(String, '/gripper_tip/state', self.on_tip_state, 10)
        self.results = []
        # Video/izleme icin olaylar (JSON): /thermal_pick/event
        self.event_pub = self.create_publisher(String, '/thermal_pick/event', 10)

    def event(self, kind, **kw):
        kw['type'] = kind
        self.event_pub.publish(String(data=json.dumps(kw, ensure_ascii=False)))

    # ---------------- sensor ----------------
    def on_temp(self, msg):
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        with self.t_lock:
            self.readings.append((t, float(msg.temperature)))
            self.readings = self.readings[-2000:]
            self.last_temp = float(msg.temperature)

    def on_contact(self, msg):
        self.contact = bool(msg.data)

    def on_tip_state(self, msg):
        self.tip_state = json.loads(msg.data)

    def tip_distance_mm(self):
        """Iki parmak sensorunun en yakin nesneye uzakligi [mm] (sol, sag)."""
        st = self.tip_state
        return tuple(round(st.get(k, {}).get('distance', -1.0) * 1000, 1) for k in ('left', 'right'))

    def sim_now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def wait_sim(self, seconds):
        t_end = self.sim_now() + seconds
        while self.sim_now() < t_end:
            self._alive()
            time.sleep(0.02)

    def window(self, t0, t1):
        with self.t_lock:
            return [(t, v) for t, v in self.readings if t0 <= t <= t1]

    def mean_last(self, span=0.3):
        now = self.sim_now()
        vals = [v for _, v in self.window(now - span, now)]
        if not vals:
            raise RuntimeError('sicaklik olcumu yok; /gripper_temperature yayinlaniyor mu?')
        return float(np.mean(vals))

    def touch_and_settle(self):
        """Temas basladiktan sonra okumanin oturmasini bekler. Doner: (okuma, std, oturma_s, temas)."""
        t_start = self.sim_now()
        t_contact = None
        while True:
            self._alive()
            now = self.sim_now()
            if t_contact is None and self.contact:
                t_contact = now
            if now - t_start > self.touch_max_s:
                break
            if t_contact is not None and now - t_contact >= self.touch_min_s:
                w = self.window(now - self.settle_window_s, now)
                if len(w) >= 5:
                    ts, vs = np.array(w).T
                    rate = abs(np.polyfit(ts - ts[0], vs, 1)[0])
                    if rate < self.settle_rate:
                        break
            time.sleep(0.02)
        now = self.sim_now()
        vals = [v for _, v in self.window(now - 0.3, now)]
        settle = (now - t_contact) if t_contact is not None else float('nan')
        return float(np.mean(vals)), float(np.std(vals)), settle, t_contact is not None and self.contact

    # ---------------- gorev ----------------
    def with_speed(self, factor):
        """Tasima hizini gecici olarak factor kat artirir (geri almak icin dondurulen fonksiyon)."""
        saved = (self.segment_s, self.linear_s, self.max_joint_speed)
        self.segment_s /= factor
        self.linear_s /= factor
        self.max_joint_speed = min(self.max_joint_speed * factor, 1.3)   # tepe ~2 rad/s siniri

        def restore():
            self.segment_s, self.linear_s, self.max_joint_speed = saved
        return restore

    def process_object(self, i, obj):
        x, y, yaw_deg = obj
        name = self.obj_names[i] if i < len(self.obj_names) else f'nesne{i + 1}'
        true_c = self.obj_true[i] if i < len(self.obj_true) else float('nan')
        yaw = math.radians(yaw_deg)
        row = {'nesne': name, 'x': x, 'y': y, 'gercek_C': true_c}
        z_grasp = self.ground_z + self.grasp_h

        self.set_status(f'[{name}] ustune gidiliyor')
        self.event('approach', obj=name, i=i)
        z_up, q_up = self.approach_height(x, y, yaw)
        self.gripper(self.g_open, 'ac')
        self.goto(x, y, z_up, yaw, f'{name} ustu', n_sym=4, q=q_up)
        row['uzak_C'] = self.mean_last()

        # parmaklar acik, nesnenin iki yaninda (dokunmadan): yakin alan
        self.event('near', obj=name, i=i)
        self.linear([x, y, z_grasp], 'parmaklar nesnenin yaninda')
        self.wait_sim(self.near_s)
        row['yakin_C'] = self.mean_last()
        row['yakin_mm'] = self.tip_distance_mm()

        # dokun
        self.event('touch', obj=name, i=i)
        self.gripper(self.g_close, 'kapat (dokun)', duration=1.0)
        temp, std, settle, contact = self.touch_and_settle()
        row.update(temas_C=temp, std_C=std, oturma_s=settle, temas=contact,
                   temas_mm=self.tip_distance_mm())
        if not contact:
            row.update(kademe='-', tepki='gecersiz', sonuc='iki parmak da temas etmedi')
            self.get_logger().warning(f'[{name}] {row["sonuc"]}')
            self.gripper(self.g_open, 'ac')
            self.linear([x, y, z_up], 'geri cekil')
            return row

        lv = classify(temp, self.edges)
        self.last_level = lv
        action = self.actions[lv]
        row.update(kademe=self.names[lv], tepki=action)
        self.set_status(f'[{name}] {temp:.2f} C -> {self.labels[lv]} -> {action}')
        self.event('decision', obj=name, i=i, temp=temp, near=row['yakin_C'], far=row['uzak_C'], settle=settle,
                   level=self.names[lv], level_i=lv, action=action, zone=self.level_zones[lv])

        if self.survey_only or action == 'reddet':
            if action == 'reddet':
                self.get_logger().warning(f'[{name}] UYARI: {self.labels[lv]} ({temp:.1f} C), birakiliyor')
                self.event('reject', obj=name, i=i)
            self.gripper(self.g_open, 'ac (eli cek)', duration=0.6)
            restore = self.with_speed(1.5)
            try:
                self.linear([x, y, z_up + 0.03], 'eli cek')
            finally:
                restore()
            row['sonuc'] = 'reddedildi, birakildi' if action == 'reddet' else 'yalnizca olcum'
            return row

        zone = self.level_zones[lv]
        slots = self.zones[zone]
        k = self.zone_used[zone]
        if k >= len(slots):
            self.get_logger().warning(f'[{name}] {zone} bolgesi dolu, nesne yerinde birakiliyor')
            self.linear([x, y, z_up], 'geri cekil')
            row['sonuc'] = f'{zone} bolgesi dolu'
            return row
        lx, ly = slots[k]

        self.event('carry', obj=name, i=i, zone=zone, speed=self.level_speed[lv])
        restore = self.with_speed(self.level_speed[lv])
        try:
            self.linear([x, y, z_up], 'kaldir')
            held = self.check_held()
            lz_up, lq_up = self.approach_height(lx, ly, 0.0)
            self.goto(lx, ly, lz_up, 0.0, f'{zone} bolgesi ustu', n_sym=4, q=lq_up)
            self.linear([lx, ly, z_grasp + 0.005], 'birakma inisi')
            self.gripper(self.g_open, 'ac (birak)')
            self.event('released', obj=name, i=i, zone=zone)
            self.linear([lx, ly, lz_up], 'geri cekil')
        finally:
            restore()
        self.zone_used[zone] += 1
        row['sonuc'] = f'{zone} bolgesine birakildi ({lx:.2f}, {ly:.2f})' + ('' if held else ' [tutma uyarisi]')
        return row

    def run(self):
        if not self.wait_ready():
            return False
        mode = 'yalnizca olcum' if self.survey_only else 'olc, sinifla, tepki ver'
        self.get_logger().info(f'{len(self.objects)} nesne, mod: {mode}; sinirlar {self.edges} C')
        self.event('start', n=len(self.objects), edges=self.edges, survey_only=self.survey_only)
        try:
            for i, obj in enumerate(self.objects):
                try:
                    self.results.append(self.process_object(i, obj))
                except RuntimeError as ex:
                    self.get_logger().error(f'nesne {i + 1}: {ex}')
                    self.release_safely()
                    self.results.append({'nesne': self.obj_names[i] if i < len(self.obj_names) else i,
                                         'sonuc': f'HATA: {ex}'})
            self.event('home')
            self.go_home()
            self.gripper(0.0, 'kapat (home)')
            self.event('end')
        finally:
            self.save_results()
        return True

    # ---------------- sonuc tablosu ----------------
    def save_results(self):
        if not self.results:
            return
        out = os.path.expanduser('~/rk6_results')
        os.makedirs(out, exist_ok=True)
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        cols = ['nesne', 'x', 'y', 'gercek_C', 'uzak_C', 'yakin_C', 'temas_C', 'std_C', 'oturma_s',
                'temas', 'yakin_mm', 'temas_mm', 'kademe', 'tepki', 'sonuc']
        base = os.path.join(out, f'thermal_{stamp}')
        with open(base + '.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
            w.writeheader()
            w.writerows(self.results)

        def fmt(v, spec):
            return format(v, spec) if isinstance(v, (int, float)) and not (
                isinstance(v, float) and math.isnan(v)) else ('-' if v in (None, '') else str(v))

        lines = [f'# rk6 sicaklik olcumu ({stamp})', '',
                 f'Sinirlar [C]: {self.edges}; kademeler: {self.names}; mod: '
                 f'{"yalnizca olcum" if self.survey_only else "tepkili"}', '',
                 '| Nesne | Gercek [C] | Uzakta [C] | Yaninda, dokunmadan [C] | Dokununca [C] | Fark [C] | '
                 'Oturma [s] | Kademe | Tepki | Sonuc |',
                 '|---|---|---|---|---|---|---|---|---|---|']
        for r in self.results:
            err = (r['temas_C'] - r['gercek_C']) if isinstance(r.get('temas_C'), float) and \
                isinstance(r.get('gercek_C'), float) else None
            lines.append(f"| {r.get('nesne')} | {fmt(r.get('gercek_C'), '.1f')} | {fmt(r.get('uzak_C'), '.2f')} | "
                         f"{fmt(r.get('yakin_C'), '.2f')} | {fmt(r.get('temas_C'), '.2f')} | {fmt(err, '+.2f')} | "
                         f"{fmt(r.get('oturma_s'), '.2f')} | {r.get('kademe', '-')} | {r.get('tepki', '-')} | "
                         f"{r.get('sonuc', '-')} |")
        with open(base + '.md', 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
        self.get_logger().info('\n' + '\n'.join(lines))
        self.get_logger().info(f'Sonuclar: {base}.csv / .md')

    # ---------------- pencere ----------------
    def camera_frame(self):
        img = super().camera_frame()
        with self.t_lock:
            t = self.last_temp
        h = img.shape[0]
        cv2.rectangle(img, (0, h - 34), (img.shape[1], h), (0, 0, 0), -1)
        if t is None:
            txt, col = 'parmak ucu sicaklik: bekleniyor', (255, 255, 255)
        else:
            lv = classify(t, self.edges)
            tc = ' TEMAS' if self.contact else ''
            txt, col = f'parmak ucu: {t:6.2f} C  {self.labels[lv]}{tc}', LEVEL_COLORS[lv % 5]
        cv2.putText(img, txt, (8, h - 11), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)
        return img


def main(args=None):
    rclpy.init(args=args)
    run_node(ThermalPick())


if __name__ == '__main__':
    main()
