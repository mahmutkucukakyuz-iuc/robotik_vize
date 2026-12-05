#!/usr/bin/env python3
"""thermal_monitor: iki parmak ucu sicaklik sensorunu tek bir standart ROS olcumune cevirir ve
canli sicaklik kademesini yayinlar.

Abone (side = left / right):
  /gripper_tip/<side>/temperature  std_msgs/Float64  [C]  (ntc_converter: ADC -> sicaklik)
  /gripper_tip/<side>/contact      std_msgs/Float64  1 = temas            (gz koprusu)
  /gripper_tip/<side>/distance     std_msgs/Float64  en yakin nesneye uzaklik [m] (gz koprusu)
Yayin:
  /gripper_temperature        sensor_msgs/Temperature  iki parmagin ortalamasi (C, frame gripper_tcp)
  /gripper_contact            std_msgs/Bool            iki parmak da temas ediyor mu
  /gripper_temperature/level  std_msgs/String          kademe adi (histerezisli)
  /gripper_tip/state          std_msgs/String          JSON: her parmagin sicaklik/temas/uzaklik
                              degeri (izleme ve video icin)

Diger node'lar yalnizca bu konulari kullanir; sensorun kaynagi (simulasyon ya da ileride gercek
termistor) degisse de asagisi degismez.
Parametreler: config/sicaklik_kademeleri.yaml (level_names, level_edges_c, hysteresis_c),
publish_hz (20).
"""
import json

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Temperature
from std_msgs.msg import Bool, Float64, String

from rk6_thermal.levels import check_edges, classify_hysteresis

SIDES = ('left', 'right')


class ThermalMonitor(Node):
    def __init__(self):
        super().__init__('thermal_monitor')
        p = self.declare_parameter
        self.names = list(p('level_names', ['cok_soguk', 'soguk', 'ilik', 'sicak', 'cok_sicak']).value)
        self.edges = check_edges(p('level_edges_c', [0.0, 15.0, 30.0, 50.0]).value, len(self.names))
        self.hyst = float(p('hysteresis_c', 0.5).value)
        self.variance = float(p('noise_variance', 0.0025).value)
        hz = float(p('publish_hz', 20.0).value)

        self.state = {s: {'temp': None, 'contact': False, 'distance': -1.0} for s in SIDES}
        self.level = None
        self.pub_t = self.create_publisher(Temperature, '/gripper_temperature', 10)
        self.pub_c = self.create_publisher(Bool, '/gripper_contact', 10)
        self.pub_l = self.create_publisher(String, '/gripper_temperature/level', 10)
        self.pub_s = self.create_publisher(String, '/gripper_tip/state', 10)
        for s in SIDES:
            base = f'/gripper_tip/{s}'
            self.create_subscription(Float64, base + '/temperature', self._setter(s, 'temp', float), 10)
            self.create_subscription(Float64, base + '/contact', self._setter(s, 'contact', lambda v: v > 0.5),
                                     qos_profile_sensor_data)
            self.create_subscription(Float64, base + '/distance', self._setter(s, 'distance', float),
                                     qos_profile_sensor_data)
        self.create_timer(1.0 / hz, self.publish)
        self.get_logger().info(f'kademeler {self.names}, sinirlar {self.edges} C, '
                               f'histerezis {self.hyst} C')

    def _setter(self, side, key, conv):
        def cb(msg):
            self.state[side][key] = conv(msg.data)
        return cb

    def publish(self):
        temps = [self.state[s]['temp'] for s in SIDES if self.state[s]['temp'] is not None]
        if not temps:
            return
        t = sum(temps) / len(temps)
        stamp = self.get_clock().now().to_msg()
        out = Temperature()
        out.header.stamp = stamp
        out.header.frame_id = 'gripper_tcp'
        out.temperature = t
        out.variance = self.variance / len(temps)
        self.pub_t.publish(out)
        contact = all(self.state[s]['contact'] for s in SIDES)
        self.pub_c.publish(Bool(data=contact))
        self.pub_s.publish(String(data=json.dumps(
            {'t': stamp.sec + stamp.nanosec * 1e-9, 'mean': t, 'contact': contact,
             **{s: self.state[s] for s in SIDES}})))

        level = classify_hysteresis(t, self.edges, self.level, self.hyst)
        if level != self.level:
            self.get_logger().info(f'{t:6.2f} C -> {self.names[level]}'
                                   f'{" (temas)" if contact else ""}')
        self.level = level
        self.pub_l.publish(String(data=self.names[level]))


def main(args=None):
    rclpy.init(args=args)
    node = ThermalMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
