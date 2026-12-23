"""Haritalama dugumu (kendi yazdigimiz; hazir SLAM paketi kullanilmaz).

Girdi : /scan (sensor_msgs/LaserScan), /odom (nav_msgs/Odometry, gurultusuz gercek poz)
Cikti : /map (nav_msgs/OccupancyGrid, frame 'map', transient_local, publish_rate Hz)

Poz eslestirme: her tarama, KENDI zaman damgasindaki robot pozuyla islenir. /odom ornekleri
tampona yazilir; tarama, tampon o anin iki yanini kapsayana kadar kuyrukta bekler, sonra iki odom
ornegi arasinda interpolasyonla poz bulunur. Sadece mesaj damgalari kullanildigi icin canli
simulasyonda da rosbag oynatmada da ayni sekilde calisir. map ile odom cakisiktir (map -> odom
birim donusum): odom, Gazebo dunya cercevesindeki gercek pozdur.
Hucre guncelleme yontemi icin grid.py basindaki aciklamaya bakin.
"""
from array import array
from collections import deque

import rclpy
from nav_msgs.msg import OccupancyGrid, Odometry
import numpy as np
from rclpy.node import Node
from rclpy.qos import (DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy,
                       qos_profile_sensor_data)
from sensor_msgs.msg import LaserScan

from .grid import LogOddsGrid, grazing_filter, mask_beams
from .pose_buffer import PoseBuffer, compose, yaw_from_quat


def stamp_to_sec(st):
    return st.sec + st.nanosec * 1e-9


class MapperCore:
    """ROS'tan bagimsiz cekirdek: hem dugum hem rosbag'den cevrimdisi harita uretimi kullanir."""

    def __init__(self, p):
        self.p = dict(p)
        self.grid = LogOddsGrid(p['width'], p['height'], p['resolution'], p['origin_x'], p['origin_y'],
                                p['l_occ'], p['l_free'], p['l_min'], p['l_max'])
        self.poses = PoseBuffer(max_age=10.0)
        self.pending = deque()
        self.laser_offset = (p['laser_x'], p['laser_y'], p['laser_yaw'])
        self.dropped = 0
        self.filtered = 0
        self.rays = 0
        self.last_stamp = None

    def add_odom(self, t, x, y, yaw):
        self.poses.add(t, x, y, yaw)
        return self.flush()

    def add_scan(self, t, scan_fields):
        self.pending.append((t, scan_fields))
        return self.flush()

    def flush(self):
        n = 0
        while self.pending:
            t, s = self.pending[0]
            latest = self.poses.latest_time()
            if latest is None or t > latest:
                if len(self.pending) > 50:   # odom gelmiyor: eski taramayi at
                    self.pending.popleft()
                    self.dropped += 1
                    continue
                break
            self.pending.popleft()
            pose = self.poses.interpolate(t)
            if pose is None:             # tamponun basindan eski tarama
                self.dropped += 1
                continue
            lp = compose(pose, self.laser_offset)
            ranges = mask_beams(s['ranges'], s['angle_min'], s['angle_increment'],
                                self.p['ignore_beam_angles'])
            ranges = grazing_filter(ranges, s['angle_min'], s['angle_increment'],
                                    self.p['min_incidence_deg'])
            self.filtered += int(np.isnan(ranges).sum() - np.isnan(np.asarray(s['ranges'], float)).sum())
            self.rays += len(ranges)
            self.grid.integrate_scan(lp, ranges, s['angle_min'], s['angle_increment'],
                                     s['range_min'], s['range_max'], self.p['max_range'],
                                     self.p['beam_step'])
            self.last_stamp = t
            n += 1
        return n


DEFAULTS = {
    'resolution': 0.05, 'width': 16.0, 'height': 12.0, 'origin_x': -1.0, 'origin_y': -1.0,
    'l_occ': 0.85, 'l_free': -0.4, 'l_min': -2.0, 'l_max': 3.5,
    'max_range': 10.0, 'beam_step': 1, 'min_incidence_deg': 10.0,
    'laser_x': 0.0, 'laser_y': 0.0, 'laser_yaw': 0.0,
    'ignore_beam_angles': [-135.0, -45.0, 45.0, 135.0],
}


def scan_fields(msg):
    return {'ranges': msg.ranges, 'angle_min': msg.angle_min, 'angle_increment': msg.angle_increment,
            'range_min': msg.range_min, 'range_max': msg.range_max}


class MapperNode(Node):
    def __init__(self):
        super().__init__('haritalama')
        for k, v in DEFAULTS.items():
            self.declare_parameter(k, v)
        self.declare_parameter('publish_rate', 1.0)
        self.declare_parameter('map_frame', 'map')
        self.declare_parameter('scan_topic', '/scan')
        self.declare_parameter('odom_topic', '/odom')
        p = {k: (list(self.get_parameter(k).value) if isinstance(v, list) else type(v)(self.get_parameter(k).value))
             for k, v in DEFAULTS.items()}
        self.core = MapperCore(p)
        self.frame = self.get_parameter('map_frame').value
        g = self.core.grid
        self.get_logger().info(
            f'izgara {g.width}x{g.height} hucre, cozunurluk {g.resolution} m, origin ({g.origin_x}, '
            f'{g.origin_y}), l_occ {g.l_occ}, l_free {g.l_free}, clamp [{g.l_min}, {g.l_max}], '
            f"max_range {p['max_range']} m, beam_step {p['beam_step']}, "
            f"min_incidence_deg {p['min_incidence_deg']}, atlanan isin acilari {p['ignore_beam_angles']}")
        map_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL, history=HistoryPolicy.KEEP_LAST)
        self.pub = self.create_publisher(OccupancyGrid, '/map', map_qos)
        self.create_subscription(Odometry, self.get_parameter('odom_topic').value, self.on_odom, 200)
        self.create_subscription(LaserScan, self.get_parameter('scan_topic').value, self.on_scan,
                                 qos_profile_sensor_data)
        rate = float(self.get_parameter('publish_rate').value)
        self.create_timer(1.0 / rate, self.publish_map)
        self.create_timer(10.0, self.report)

    def on_odom(self, msg):
        q = msg.pose.pose.orientation
        self.core.add_odom(stamp_to_sec(msg.header.stamp), msg.pose.pose.position.x,
                           msg.pose.pose.position.y, yaw_from_quat(q.x, q.y, q.z, q.w))

    def on_scan(self, msg):
        self.core.add_scan(stamp_to_sec(msg.header.stamp), scan_fields(msg))

    def report(self):
        g = self.core.grid
        self.get_logger().info(f'islenen tarama: {g.scans}, atlanan: {self.core.dropped}, '
                               f'filtrelenen isin: {self.core.filtered}/{self.core.rays}, '
                               f'bilinen hucre: {int(g.observed.sum())}')

    def publish_map(self):
        g = self.core.grid
        m = OccupancyGrid()
        m.header.frame_id = self.frame
        m.header.stamp = self.get_clock().now().to_msg()
        m.info.map_load_time = m.header.stamp
        m.info.resolution = g.resolution
        m.info.width = g.width
        m.info.height = g.height
        m.info.origin.position.x = g.origin_x
        m.info.origin.position.y = g.origin_y
        m.info.origin.orientation.w = 1.0
        m.data = array('b', g.to_occupancy().tobytes())
        self.pub.publish(m)


def main():
    rclpy.init()
    node = MapperNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    except Exception:  # noqa: BLE001  (Ctrl+C sirasinda baglam kapanirsa sessiz cik)
        if rclpy.ok():
            raise
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
