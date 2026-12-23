"""Kaydedilmis bir surusten (rosbag2: /scan + /odom) haritayi cevrimdisi yeniden uretir.

Haritalama dugumuyle AYNI cekirdek (MapperCore) kullanilir; mesajlar bag'deki sirayla, kendi
zaman damgalariyla islenir. Boylece ayni surus farkli parametrelerle, mesaj kaybi olmadan ve
tekrarlanabilir bicimde haritalanir.

  ros2 run rk6_mapping bagdan_harita --bag ~/rt_q2_bags/k1 --cikti /tmp/h010 --ayar resolution=0.10
"""
import argparse
import os
import time

import yaml

from .map_io import save_map
from .mapper_node import DEFAULTS, MapperCore
from .paths import package_root
from .pose_buffer import yaw_from_quat


def stamp_sec(st):
    return st.sec + st.nanosec * 1e-9


def read_params(path=None, overrides=()):
    p = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}
    path = path or os.path.join(package_root(), 'config', 'haritalama.yaml')
    if path and os.path.isfile(path):
        with open(path, encoding='utf-8') as f:
            d = yaml.safe_load(f)
        rp = d.get('haritalama', {}).get('ros__parameters', {})
        for k in p:
            if k in rp:
                p[k] = [float(v) for v in rp[k]] if isinstance(DEFAULTS[k], list) else type(DEFAULTS[k])(rp[k])
    for o in overrides:
        k, v = o.split('=', 1)
        if k not in DEFAULTS:
            raise SystemExit(f'bilinmeyen parametre: {k}')
        if isinstance(DEFAULTS[k], list):
            p[k] = [float(t) for t in v.strip('[]').split(',') if t.strip()]
        else:
            p[k] = float(v) if isinstance(DEFAULTS[k], float) else type(DEFAULTS[k])(v)
    return p


def iter_bag(bag, topics=('/scan', '/odom')):
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from rosidl_runtime_py.utilities import get_message
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=bag, storage_id=''),
                rosbag2_py.ConverterOptions('cdr', 'cdr'))
    types = {t.name: t.type for t in reader.get_all_topics_and_types()}
    reader.set_filter(rosbag2_py.StorageFilter(topics=list(topics)))
    cls = {t: get_message(types[t]) for t in topics if t in types}
    while reader.has_next():
        topic, raw, _t = reader.read_next()
        yield topic, deserialize_message(raw, cls[topic])


def map_from_bag(bag, params):
    core = MapperCore(params)
    n_scan = n_odom = 0
    for topic, msg in iter_bag(bag):
        if topic == '/odom':
            q = msg.pose.pose.orientation
            core.add_odom(stamp_sec(msg.header.stamp), msg.pose.pose.position.x,
                          msg.pose.pose.position.y, yaw_from_quat(q.x, q.y, q.z, q.w))
            n_odom += 1
        else:
            core.add_scan(stamp_sec(msg.header.stamp),
                          {'ranges': msg.ranges, 'angle_min': msg.angle_min,
                           'angle_increment': msg.angle_increment, 'range_min': msg.range_min,
                           'range_max': msg.range_max})
            n_scan += 1
    core.flush()
    return core, n_scan, n_odom


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bag', required=True)
    ap.add_argument('--cikti', required=True, help='harita on eki (uzantisiz)')
    ap.add_argument('--parametreler', default=None, help='haritalama.yaml (varsayilan: paketteki)')
    ap.add_argument('--ayar', nargs='*', default=[], help='parametre ezme: ad=deger')
    a = ap.parse_args(argv)
    p = read_params(a.parametreler, a.ayar)
    t0 = time.time()
    core, ns, no = map_from_bag(a.bag, p)
    g = core.grid
    pgm, yml = save_map(a.cikti, g.to_occupancy(), g.resolution, (g.origin_x, g.origin_y, 0.0))
    print(f'bag: {ns} tarama, {no} odom; islenen tarama {g.scans}, atlanan {core.dropped}; '
          f'{time.time() - t0:.1f} s; yazildi {pgm}, {yml}')


if __name__ == '__main__':
    main()
