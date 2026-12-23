#!/usr/bin/env python3
"""demo_recorder: video icin ham kayit. Genel bakis ve bilek kamerasi karelerini, IR sicakligini
ve thermal_pick olaylarini SIMULASYON zamaniyla diske yazar. Video sonra compose_video ile
kare kare birlestirilir (kayit gercek zamandan bagimsiz; simulasyon yavaslasa da video akici).

Cikti (out_dir, varsayilan ~/rk6_video_raw):
  overview/<ns>.jpg   genel bakis kamerasi (ad = sim zamani, ns)
  wrist/<ns>.jpg      bilek kamerasi (en fazla wrist_hz)
  log.jsonl           {"t": sim_s, "kind": "temp"|"event"|"tip"|"chain"|"state"|"warning"|"valid", ...}
                      temp: iki parmak ortalamasi + variance (-1 = olcum gecersiz);
                      tip: temas, parmak-nesne uzakligi, gecerlilik durumu (status);
                      chain: her parmagin ham ADC sayisi, NTC direnci ve cevrilen sicakligi;
                      state: /thermal/state (durum makinesinin o anki durumu, JSON);
                      warning: /thermal/warning metni;
                      valid: /gripper_temperature/valid ve /status (yalniz degistiginde)
"""
import json
import os
import shutil

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from sensor_msgs.msg import Image, Temperature
from std_msgs.msg import Bool, Float64, String

from rk6_thermal.ros_util import spin_until_shutdown


def stamp_s(msg):
    return msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9


class DemoRecorder(Node):
    def __init__(self):
        super().__init__('demo_recorder')
        self.out = os.path.expanduser(self.declare_parameter('out_dir', '~/rk6_video_raw').value)
        self.wrist_hz = float(self.declare_parameter('wrist_hz', 15.0).value)
        self.quality = int(self.declare_parameter('jpeg_quality', 92).value)
        if os.path.isdir(self.out):
            shutil.rmtree(self.out)
        os.makedirs(os.path.join(self.out, 'overview'))
        os.makedirs(os.path.join(self.out, 'wrist'))
        self.log = open(os.path.join(self.out, 'log.jsonl'), 'w', encoding='utf-8')
        self.bridge = CvBridge()
        self.last_wrist = -1e9
        self.n_over = 0
        # Guvenilir QoS: buyuk goruntuler best-effort ile parcalanip rastgele dusuyordu
        # (olculen: 15 Hz yerine ~7.5 Hz, bosluklar 1/15 s'nin katlari)
        qos = QoSProfile(depth=50, reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(Image, '/overview_camera/image_raw', self.on_over, qos)
        self.create_subscription(Image, '/wrist_camera/image_raw', self.on_wrist, qos)
        self.create_subscription(Temperature, '/gripper_temperature', self.on_temp, 10)
        self.create_subscription(String, '/thermal_pick/event', self.on_event, 10)
        self.create_subscription(String, '/gripper_tip/state', self.on_tip, 10)
        # sensor okuma zinciri: ham ADC, hesaplanan NTC direnci, cevrilen sicaklik (her parmak)
        for side in ('left', 'right'):
            for key in ('adc', 'ntc_ohm', 'temperature'):
                self.create_subscription(Float64, f'/gripper_tip/{side}/{key}', self._chain(side, key),
                                         qos_profile_sensor_data)
        # durum makinesi (latched yayinci: TRANSIENT_LOCAL), uyarilar, olcum gecerliligi
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(String, '/thermal/state', self.on_state, latched)
        self.create_subscription(String, '/thermal/warning', self.on_warning, 10)
        self.valid = None
        self.status = None
        self.create_subscription(Bool, '/gripper_temperature/valid', self.on_valid, 10)
        self.create_subscription(String, '/gripper_temperature/status', self.on_status, 10)
        self.create_timer(10.0, lambda: self.get_logger().info(f'{self.n_over} genel bakis karesi'))
        self.get_logger().info(f'kayit: {self.out}')

    def _write(self, rec):
        self.log.write(json.dumps(rec, ensure_ascii=False) + '\n')
        self.log.flush()

    def _save(self, msg, sub):
        t = stamp_s(msg)
        img = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        cv2.imwrite(os.path.join(self.out, sub, f'{int(t * 1e9):016d}.jpg'), img,
                    [cv2.IMWRITE_JPEG_QUALITY, self.quality])
        return t

    def on_over(self, msg):
        self._save(msg, 'overview')
        self.n_over += 1

    def on_wrist(self, msg):
        t = stamp_s(msg)
        if t - self.last_wrist >= 1.0 / self.wrist_hz - 1e-6:
            self.last_wrist = t
            self._save(msg, 'wrist')

    def on_temp(self, msg):
        self._write({'t': stamp_s(msg), 'kind': 'temp', 'value': msg.temperature, 'var': msg.variance})

    def _now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def on_state(self, msg):
        rec = json.loads(msg.data)
        self._write({'t': self._now(), 'kind': 'state', 'state': rec.get('durum'), 'obj': rec.get('nesne'),
                     't_pub': rec.get('t')})

    def on_warning(self, msg):
        self._write({'t': self._now(), 'kind': 'warning', 'text': msg.data})

    def _valid_rec(self):
        self._write({'t': self._now(), 'kind': 'valid', 'valid': self.valid, 'status': self.status})

    def on_valid(self, msg):
        if msg.data != self.valid:
            self.valid = msg.data
            self._valid_rec()

    def on_status(self, msg):
        if msg.data != self.status:
            self.status = msg.data
            self._valid_rec()

    def _chain(self, side, key):
        def cb(msg):
            self._write({'t': self.get_clock().now().nanoseconds * 1e-9, 'kind': 'chain',
                         'side': side, 'key': key, 'v': msg.data})
        return cb

    def on_tip(self, msg):
        rec = json.loads(msg.data)
        self._write({'t': rec['t'], 'kind': 'tip', 'contact': rec['contact'],
                     'dl': rec['left']['distance'], 'dr': rec['right']['distance'],
                     'cl': rec['left']['contact'], 'cr': rec['right']['contact'],
                     'valid': rec.get('valid'), 'status': rec.get('status')})

    def on_event(self, msg):
        t = self.get_clock().now().nanoseconds * 1e-9
        rec = json.loads(msg.data)
        rec.update(t=t, kind='event')
        self._write(rec)
        self.get_logger().info(f'olay {rec.get("type")} {rec.get("obj", "")}')


def main(args=None):
    rclpy.init(args=args)
    node = DemoRecorder()
    try:
        # Kapanista (SIGINT) baglam, spin bekleme kumesini kurarken kapanmis olabilir; rclpy o zaman
        # KeyboardInterrupt yerine "RCLError: failed to initialize wait set ... context is not valid"
        # firlatir. spin_until_shutdown bunu kapanis sayar; baglam gecerliyken gelen hata yine cikar.
        spin_until_shutdown(node)
    finally:
        node.log.close()        # node yok edildikten sonra: artik hicbir callback yazmaz


if __name__ == '__main__':
    main()
