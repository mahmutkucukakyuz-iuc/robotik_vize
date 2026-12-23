#!/usr/bin/env python3
"""Soru 1 sensor karsilastirmasi: Gazebo eklentisi (/gripper_tip) ve sanal sensor dugumu (/gripper_tip_node)
ciktilarini kaydeder. Kullanim: python3 sensor_kayit.py kayit.json (Ctrl+C ile biter). Bkz. sensor_karsilastir.sh"""
import json, sys, rclpy
from rclpy.node import Node
from std_msgs.msg import Float64
from rclpy.qos import qos_profile_sensor_data
class K(Node):
    def __init__(self):
        super().__init__('q1_kayit', parameter_overrides=[rclpy.parameter.Parameter('use_sim_time', value=True)])
        self.rows = []
        for pre in ('/gripper_tip', '/gripper_tip_node'):
            for s in ('left', 'right'):
                for k in ('ideal_temperature', 'distance', 'contact', 'adc'):
                    self.create_subscription(Float64, f'{pre}/{s}/{k}', self.cb(pre, s, k), qos_profile_sensor_data)
    def cb(self, pre, s, k):
        def f(m):
            self.rows.append((self.get_clock().now().nanoseconds * 1e-9, pre, s, k, m.data))
        return f
rclpy.init(); n = K()
try:
    rclpy.spin(n)
except BaseException:
    pass
json.dump(n.rows, open(sys.argv[1], 'w'))
