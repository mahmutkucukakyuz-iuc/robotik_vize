"""Harita kaydedici: /map'ten bir OccupancyGrid alir, nav2 bicimli .pgm + .yaml yazar.

nav2_map_server bu makinede kurulu degil; bu dugum map_saver_cli ile ayni dosya bicimini uretir
(mode trinary, occupied_thresh 0.65, free_thresh 0.25, negate 0). Kullanim:
  ros2 run rk6_mapping harita_kaydet --ros-args -p dosya:=$HOME/harita
nav2_map_server kuruluysa ayni is icin:  ros2 run nav2_map_server map_saver_cli -f ~/harita
"""
import os
import sys

import numpy as np
import rclpy
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

from .map_io import save_map


class MapSaver(Node):
    def __init__(self):
        super().__init__('harita_kaydet')
        self.declare_parameter('dosya', os.path.join(os.path.expanduser('~'), 'harita'))
        self.declare_parameter('topic', '/map')
        self.declare_parameter('occupied_thresh', 0.65)
        self.declare_parameter('free_thresh', 0.25)
        self.declare_parameter('zaman_asimi', 10.0)
        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.done = False
        self.ok = False
        self.create_subscription(OccupancyGrid, self.get_parameter('topic').value, self.on_map, qos)

    def on_map(self, msg):
        if self.done:
            return
        data = np.array(msg.data, dtype=np.int8).reshape(msg.info.height, msg.info.width)
        q = msg.info.origin.orientation
        if abs(q.z) > 1e-6 or abs(q.x) > 1e-6 or abs(q.y) > 1e-6:
            self.get_logger().warning('harita origin donuklugu sifir degil; yaw 0 yaziliyor')
        prefix = os.path.expanduser(self.get_parameter('dosya').value)
        pgm, yml = save_map(prefix, data, msg.info.resolution,
                            (msg.info.origin.position.x, msg.info.origin.position.y, 0.0),
                            self.get_parameter('occupied_thresh').value,
                            self.get_parameter('free_thresh').value)
        known = int((data >= 0).sum())
        self.get_logger().info(f'harita kaydedildi: {pgm} ve {yml} ({msg.info.width}x{msg.info.height}, '
                               f'{msg.info.resolution} m, bilinen hucre {known})')
        self.done = True
        self.ok = True


def main():
    rclpy.init()
    node = MapSaver()
    timeout = float(node.get_parameter('zaman_asimi').value)
    start = node.get_clock().now()
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.2)
            if (node.get_clock().now() - start).nanoseconds * 1e-9 > timeout:
                node.get_logger().error(f'{timeout:.0f} s icinde /map alinamadi')
                break
    except KeyboardInterrupt:
        pass
    ok = node.ok
    node.destroy_node()
    rclpy.try_shutdown()
    sys.exit(0 if ok else 1)
