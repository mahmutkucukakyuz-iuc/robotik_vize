#!/usr/bin/env python3
"""thermal_monitor: iki parmak ucu sicaklik sensorunu tek bir standart ROS olcumune cevirir ve
canli sicaklik kademesini yayinlar.

Abone (side = left / right):
  /gripper_tip/<side>/temperature  std_msgs/Float64  [C]  (ntc_converter: ADC -> sicaklik)
  /gripper_tip/<side>/contact      std_msgs/Float64  1 = temas            (gz koprusu)
  /gripper_tip/<side>/distance     std_msgs/Float64  en yakin nesneye uzaklik [m] (gz koprusu)
Yayin:
  /gripper_temperature        sensor_msgs/Temperature  iki parmagin ortalamasi (C, frame gripper_tcp).
                              variance < 0 (-1) = OLCUM GECERSIZ (asagiya bakin); gecerliyken
                              gurultu modelinden: sum_i (sigma_LSB^2 + 1/12) (dT/dADC)_i^2 / n^2
                              (dT/dADC o sicakliktaki ADC adimi; 85 C'de ~0.36 C, 20 C'de ~0.10 C)
  /gripper_contact            std_msgs/Bool            iki parmak da temas ediyor mu
  /gripper_temperature/valid  std_msgs/Bool            olcum gecerli mi (= iki parmak da temasta)
  /gripper_temperature/status std_msgs/String          TEMAS | YAKIN_ALAN | NESNE_YOK | SENSOR_YOK
  /gripper_temperature/level  std_msgs/String          kademe adi (histerezisli)
  /gripper_tip/state          std_msgs/String          JSON: her parmagin sicaklik/temas/uzaklik
                              degeri (izleme ve video icin)

Algilama mesafesi ve gecerlilik (Soru 1):
  Sensor temasli: nesne sicakligini yalniz dokunurken (iki parmak da d <= contact_distance = 1.5 mm)
  verir. 1.5 < d < near_range (20 mm) yakin alanda okuma nesneye dogru yalniz zayifca kayar
  (karar icin guvenilmez), d >= 20 mm'de yalniz ortam sicakligi okunur. Bu yuzden:
    TEMAS       iki parmak da d <= 1.5 mm  -> valid = true,  variance = gurultu varyansi
    YAKIN_ALAN  en az bir parmak d < 20 mm -> valid = false, variance = -1
    NESNE_YOK   algilama alaninda nesne yok -> valid = false, variance = -1
    SENSOR_YOK  bir parmaktan stale_s (0.5 s) boyunca veri gelmedi (sensor node'u durdu, TF yok,
                kablo koptu) -> valid = false, variance = -1 (bayat veri gecerli sayilmaz)
  Karar node'u (thermal_pick) yalniz gecerli orneklerle karar verir.

Diger node'lar yalnizca bu konulari kullanir; sensorun kaynagi (simulasyon ya da ileride gercek
termistor) degisse de asagisi degismez.
Parametreler: config/sicaklik_kademeleri.yaml (level_names, level_edges_c, hysteresis_c,
contact_distance, near_range), config/ntc_5v.yaml (nominal devre: varyans hesabi), noise_lsb (0.5),
stale_s (0.5), publish_hz (20).
"""
import json

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Temperature
from std_msgs.msg import Bool, Float64, String

from rk6_thermal.levels import check_edges, classify_hysteresis
from rk6_thermal.ntc import NtcCircuit
from rk6_thermal.ros_util import spin_until_shutdown

SIDES = ('left', 'right')


class ThermalMonitor(Node):
    def __init__(self):
        super().__init__('thermal_monitor')
        p = self.declare_parameter
        self.names = list(p('level_names', ['cok_soguk', 'soguk', 'ilik', 'sicak', 'cok_sicak']).value)
        self.edges = check_edges(p('level_edges_c', [0.0, 15.0, 30.0, 50.0]).value, len(self.names))
        self.hyst = float(p('hysteresis_c', 0.5).value)
        self.noise_lsb = float(p('noise_lsb', 0.5).value)
        self.circuit = NtcCircuit(
            supply_v=float(p('supply_v', 5.0).value), adc_vref=float(p('adc_vref', 5.0).value),
            adc_bits=int(p('adc_bits', 10).value), r_fixed=float(p('r_fixed', 10000.0).value),
            r0=float(p('r0', 10000.0).value), beta=float(p('beta', 3950.0).value),
            t0_c=float(p('t0_c', 25.0).value))
        self.stale_s = float(p('stale_s', 0.5).value)
        self.t_rx = {s: None for s in SIDES}     # her parmaktan son sicaklik mesajinin zamani [s]
        hz = float(p('publish_hz', 20.0).value)
        self.contact_distance = float(p('contact_distance', 0.0015).value)
        self.near_range = float(p('near_range', 0.02).value)

        self.state = {s: {'temp': None, 'contact': False, 'distance': -1.0} for s in SIDES}
        self.level = None
        self.pub_t = self.create_publisher(Temperature, '/gripper_temperature', 10)
        self.pub_c = self.create_publisher(Bool, '/gripper_contact', 10)
        self.pub_l = self.create_publisher(String, '/gripper_temperature/level', 10)
        self.pub_s = self.create_publisher(String, '/gripper_tip/state', 10)
        self.pub_v = self.create_publisher(Bool, '/gripper_temperature/valid', 10)
        self.pub_st = self.create_publisher(String, '/gripper_temperature/status', 10)
        self.status = None
        for s in SIDES:
            base = f'/gripper_tip/{s}'
            self.create_subscription(Float64, base + '/temperature', self._temp_cb(s), 10)
            self.create_subscription(Float64, base + '/contact', self._setter(s, 'contact', lambda v: v > 0.5),
                                     qos_profile_sensor_data)
            self.create_subscription(Float64, base + '/distance', self._setter(s, 'distance', float),
                                     qos_profile_sensor_data)
        self.create_timer(1.0 / hz, self.publish)
        self.get_logger().info(f'kademeler {self.names}, sinirlar {self.edges} C, '
                               f'histerezis {self.hyst} C; gecerli olcum: iki parmak temasta '
                               f'(d <= {self.contact_distance * 1000:.1f} mm), yakin alan < '
                               f'{self.near_range * 1000:.0f} mm')

    def _setter(self, side, key, conv):
        def cb(msg):
            self.state[side][key] = conv(msg.data)
        return cb

    def _temp_cb(self, side):
        def cb(msg):
            self.state[side]['temp'] = float(msg.data)
            self.t_rx[side] = self.now_s()
        return cb

    def now_s(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def stale(self, side, now):
        t = self.t_rx[side]
        return t is None or now - t > self.stale_s or now < t - 1.0     # (saat geri sardiysa da)

    def variance_of(self, temps):
        """Iki parmak ortalamasinin gurultu varyansi [C^2] (gurultu modelinden)."""
        sds = [self.circuit.reading_std_c(t, self.noise_lsb) for t in temps]
        if any(sd is None for sd in sds):
            return -1.0
        return sum(sd * sd for sd in sds) / len(sds) ** 2

    def validity(self, now=None):
        """TEMAS (gecerli) | YAKIN_ALAN | NESNE_YOK | SENSOR_YOK (gecersiz)."""
        now = self.now_s() if now is None else now
        if any(self.stale(s, now) for s in SIDES):
            return 'SENSOR_YOK'
        if all(self.state[s]['contact'] for s in SIDES):
            return 'TEMAS'
        ds = [self.state[s]['distance'] for s in SIDES]
        if any(0.0 <= d < self.near_range for d in ds):
            return 'YAKIN_ALAN'
        return 'NESNE_YOK'

    def publish(self):
        temps = [self.state[s]['temp'] for s in SIDES if self.state[s]['temp'] is not None]
        if not temps:
            return
        t = sum(temps) / len(temps)
        stamp = self.get_clock().now().to_msg()
        status = self.validity(stamp.sec + stamp.nanosec * 1e-9)
        valid = status == 'TEMAS'
        contact = valid
        out = Temperature()
        out.header.stamp = stamp
        out.header.frame_id = 'gripper_tcp'
        out.temperature = t
        out.variance = self.variance_of(temps) if valid else -1.0
        self.pub_v.publish(Bool(data=valid))
        self.pub_st.publish(String(data=status))
        self.pub_t.publish(out)
        self.pub_c.publish(Bool(data=contact))
        if status != self.status:
            self.get_logger().info(f'olcum durumu: {status} ({"gecerli" if valid else "GECERSIZ"})')
            self.status = status
        self.pub_s.publish(String(data=json.dumps(
            {'t': stamp.sec + stamp.nanosec * 1e-9, 'mean': t, 'contact': contact, 'valid': valid,
             'status': status, **{s: self.state[s] for s in SIDES}})))

        level = classify_hysteresis(t, self.edges, self.level, self.hyst)
        if level != self.level:
            self.get_logger().info(f'{t:6.2f} C -> {self.names[level]}'
                                   f'{" (temas)" if contact else ""}')
        self.level = level
        self.pub_l.publish(String(data=self.names[level]))


def main(args=None):
    rclpy.init(args=args)
    spin_until_shutdown(ThermalMonitor())


if __name__ == '__main__':
    main()
