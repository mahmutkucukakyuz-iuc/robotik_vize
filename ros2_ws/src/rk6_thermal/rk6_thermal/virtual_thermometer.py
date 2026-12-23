#!/usr/bin/env python3
"""virtual_thermometer: parmak ucu sicaklik sensorlerinin SANAL SENSOR node'u (Soru 1).

Gazebo eklentisindeki (rk6_fingertip_thermometer) modelin aynisini bir ROS 2 node'u olarak calistirir
(isil model ve elektrik zinciri: rk6_thermal/thermal_model.py). Sensor kamera DEGIL; temasli bir
termistor gibi davranir: uzaktayken yalniz oda sicakligi, nesnenin birkac mm yaninda zayif
isinma/soguma, dokununca (d <= 1.5 mm) nesnenin sicakligi.

Girdiler:
  TF  world -> gripper_<side>_tip_sensor   parmak ucu sensor noktalarinin konumu
                                            (robot_state_publisher, /joint_states'ten)
  /thermal/object_poses  tf2_msgs/TFMessage  nesnelerin CANLI pozlari (her kupun Gazebo
                                            PosePublisher'i /model/<model>/pose koprusu; nesne
                                            tasindikca guncellenir). Gelene kadar yerlesim
                                            dosyasindaki konumlar kullanilir.
  layout_file (parametre)                   nesne adi, sicakligi [C], boyutu, ortam sicakligi
Her integrate_hz adiminda (simulasyon zamani) her parmak icin:
  1. sensor noktasinin her kutunun yuzeyine en kisa uzakligi (donuk kutu, icindeyse 0)
  2. isil durum kesin ustel guncellemeyle ilerletilir (bkz. thermal_model.py)
  3. publish_hz'de: NTC + gerilim bolucu + 10 bit ADC + Gauss gurultusu -> ham ADC sayisi
Yayinlar (Gazebo eklentisiyle AYNI adlar; ntc_converter ve thermal_monitor degismeden calisir):
  /gripper_tip/<side>/adc                std_msgs/Float64  ham ADC sayisi (0..1023, gurultulu)
  /gripper_tip/<side>/ideal_temperature  std_msgs/Float64  elemanin gercek sicakligi [C] (tanilama)
  /gripper_tip/<side>/contact            std_msgs/Float64  1 = temas (d <= contact_distance)
  /gripper_tip/<side>/distance           std_msgs/Float64  en yakin nesne yuzeyine uzaklik [m]

Parametreler: layout_file, world_frame (world), sides, integrate_hz (100), publish_hz (20),
tau_ambient (4.0), tau_contact (0.15), near_gain (1.9), near_range (0.02), contact_distance
(0.0015), supply_v, adc_vref, adc_bits, r_fixed, r0, beta, t0_c, r0_error_left (+0.004),
r0_error_right (-0.006), noise_lsb (0.5), seed (-1: rastgele), topic_prefix (/gripper_tip; Gazebo
eklentisiyle yan yana karsilastirma icin baska bir onek verilebilir).
"""
import math

import rclpy
from rclpy.node import Node
from rclpy.time import Time
from std_msgs.msg import Float64
from tf2_msgs.msg import TFMessage
from tf2_ros import Buffer, TransformListener

from rk6_thermal import layout as layout_mod
from rk6_thermal.thermal_model import (Electrical, FingertipSensor, ThermalParams, box_distance,
                                       make_rng)
from rk6_thermal.ros_util import spin_until_shutdown


class VirtualThermometer(Node):
    def __init__(self):
        super().__init__('virtual_thermometer')
        p = self.declare_parameter
        path = str(p('layout_file', '').value)
        if not path:
            raise RuntimeError('layout_file parametresi gerekli (cozulmus yerlesim YAML)')
        self.lay = layout_mod.load(path)
        self.world_frame = str(p('world_frame', 'world').value)
        self.sides = list(p('sides', ['left', 'right']).value)
        self.integrate_hz = float(p('integrate_hz', 100.0).value)
        self.publish_every = max(1, int(round(self.integrate_hz / float(p('publish_hz', 20.0).value))))
        th = ThermalParams(
            tau_ambient=float(p('tau_ambient', 4.0).value), tau_contact=float(p('tau_contact', 0.15).value),
            near_gain=float(p('near_gain', 1.9).value), near_range=float(p('near_range', 0.02).value),
            contact_distance=float(p('contact_distance', 0.0015).value))
        el = dict(supply_v=float(p('supply_v', 5.0).value), adc_vref=float(p('adc_vref', 5.0).value),
                  adc_bits=int(p('adc_bits', 10).value), r_fixed=float(p('r_fixed', 10000.0).value),
                  r0=float(p('r0', 10000.0).value), beta=float(p('beta', 3950.0).value),
                  t0_c=float(p('t0_c', 25.0).value), noise_lsb=float(p('noise_lsb', 0.5).value))
        r0_err = {'left': float(p('r0_error_left', 0.004).value),
                  'right': float(p('r0_error_right', -0.006).value)}
        seed = int(p('seed', -1).value)
        self.rng = make_rng(None if seed < 0 else seed)
        self.sensors = {s: FingertipSensor(thermal=th, electrical=Electrical(r0_error=r0_err.get(s, 0.0), **el))
                        for s in self.sides}

        # nesneler: model adi -> {sicaklik, boyut, poz}
        s = self.lay['kup_kenar_m']
        self.objects = {}
        for o in layout_mod.real_objects(self.lay):     # bos test kayitlari sensorde yok
            yaw = math.radians(o['yaw_deg'])
            self.objects[layout_mod.model_name(o)] = {
                'ad': o['ad'], 't': o['sicaklik_c'], 'size': (s, s, s),
                'pos': (o['x'], o['y'], s / 2), 'quat': (0.0, 0.0, math.sin(yaw / 2), math.cos(yaw / 2))}
        self.live = set()

        self.tf = Buffer()
        self.tf_listener = TransformListener(self.tf, self)
        self.create_subscription(TFMessage, '/thermal/object_poses', self.on_poses, 10)
        prefix = str(p('topic_prefix', '/gripper_tip').value).rstrip('/')
        self.pubs = {}
        for sd in self.sides:
            b = f'{prefix}/{sd}'
            self.pubs[sd] = {k: self.create_publisher(Float64, f'{b}/{k}', 10)
                             for k in ('adc', 'ideal_temperature', 'contact', 'distance')}
        self.t_last = None
        self.n_step = 0
        self.warned_tf = False
        self.create_timer(1.0 / self.integrate_hz, self.step)
        self.get_logger().info(
            f'sanal sensor: {len(self.objects)} nesne ({self.lay["ad"]}), ortam {self.lay["ortam_c"]} C; '
            f'temas <= {th.contact_distance * 1000:.1f} mm (tau {th.tau_contact} s), yakin alan < '
            f'{th.near_range * 1000:.0f} mm, tau_ortam {th.tau_ambient} s; ADC {el["adc_bits"]} bit, '
            f'Gauss gurultu sigma {el["noise_lsb"]} LSB; {self.integrate_hz:.0f} Hz entegrasyon, '
            f'{self.integrate_hz / self.publish_every:.0f} Hz yayin')

    def on_poses(self, msg):
        for tr in msg.transforms:
            name = tr.child_frame_id.split('::')[-1]
            o = self.objects.get(name)
            if o is None:
                continue
            t, q = tr.transform.translation, tr.transform.rotation
            o['pos'] = (t.x, t.y, t.z)
            o['quat'] = (q.x, q.y, q.z, q.w)
            if name not in self.live:
                self.live.add(name)
                if len(self.live) == len(self.objects):
                    self.get_logger().info('tum nesnelerin canli pozlari Gazebo\'dan geliyor')

    def tip_position(self, side):
        try:
            tr = self.tf.lookup_transform(self.world_frame, f'gripper_{side}_tip_sensor', Time())
        except Exception as ex:  # noqa: BLE001  (TF henuz yok)
            if not self.warned_tf:
                self.get_logger().info(f'TF bekleniyor: {ex}')
                self.warned_tf = True
            return None
        t = tr.transform.translation
        return (t.x, t.y, t.z)

    def step(self):
        now = self.get_clock().now().nanoseconds * 1e-9
        if now <= 0.0:
            return          # /clock henuz yok
        dt = 0.0 if self.t_last is None else now - self.t_last
        if dt < 0:          # simulasyon sifirlandi
            dt = 0.0
        self.t_last = now
        tips = {s: self.tip_position(s) for s in self.sides}
        if any(v is None for v in tips.values()):
            return
        amb = self.lay['ortam_c']
        for s, pt in tips.items():
            objs = [(box_distance(pt, o['pos'], o['quat'], o['size']), o['t']) for o in self.objects.values()]
            self.sensors[s].step(dt, amb, objs)
        self.n_step += 1
        if self.n_step % self.publish_every:
            return
        for s, sen in self.sensors.items():
            pb = self.pubs[s]
            pb['adc'].publish(Float64(data=sen.adc(self.rng)))
            pb['ideal_temperature'].publish(Float64(data=float(sen.temp_c)))
            pb['contact'].publish(Float64(data=1.0 if sen.contact else 0.0))
            pb['distance'].publish(Float64(data=float(sen.distance)))


def main(args=None):
    rclpy.init(args=args)
    spin_until_shutdown(VirtualThermometer())


if __name__ == '__main__':
    main()
