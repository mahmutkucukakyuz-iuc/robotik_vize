"""video_kaydedici: Soru 2 demo videosu icin ham kayit (yalniz video araci; haritalama mantigina dokunmaz).

Bir kesif kosusu boyunca SIMULASYON zamaniyla diske yazar:
  maps/<ns>.npy     /map (int8 [h, w], satir 0 altta), her yayinda (1 Hz)
  scans.f32         /scan araliklari (float32, tarama basina n isin, art arda)
  ust/<ns>.jpg      ustten Gazebo goruntusu: dunyaya gecici, statik bir kamera eklenir
                    (gazebo_goruntu ile ayni yontem), goruntu ros_gz_bridge ile alinir
  log.jsonl         {"t": sim_s, "kind": "odom"|"scan"|"yol"|"bitti"|"kesif_log"|"map"|"bilgi", ...}
                    yol: /kesif/yol (son nokta = kesif hedefi); kesif_log: /rosout'taki 'kesif' satirlari
  hazir             ilk kamera karesi geldiginde olusur (kesif dugumu bundan sonra baslatilir)

Kullanim (haritalama.launch.py gui:=false acikken):
  ros2 run rk6_mapping video_kaydedici --ros-args -p use_sim_time:=true -p out_dir:=$HOME/rk6_q2_video_raw
"""
import json
import math
import os
import shutil
import subprocess
import threading

import cv2
import numpy as np
import rclpy
from nav_msgs.msg import OccupancyGrid, Odometry, Path
from rcl_interfaces.msg import Log
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from sensor_msgs.msg import Image, LaserScan
from std_msgs.msg import Bool

from .gazebo_goruntu import camera_sdf
from .pose_buffer import yaw_from_quat

CAM_NAME = 'rk6_video_kamerasi'
CAM_TOPIC = '/rk6_video/ust'


def ust_kamera(cx, cy, z, half_w):
    """Ustten kamera pozu: goruntunun sagi +x, ustu +y; zeminde 2*half_w genislik gorur."""
    return (cx, cy, z, 0.0, math.pi / 2, math.pi / 2), 2 * math.atan(half_w / z)


def stamp_s(st):
    return st.sec + st.nanosec * 1e-9


class VideoKaydedici(Node):
    def __init__(self):
        super().__init__('video_kaydedici')
        dp = self.declare_parameter
        self.out = os.path.expanduser(dp('out_dir', '~/rk6_q2_video_raw').value)
        self.cam_on = bool(dp('kamera', True).value)
        self.cam_hz = float(dp('kamera_hz', 4.0).value)
        self.cam_w = int(dp('kamera_genislik', 1280).value)
        self.cam_h = int(dp('kamera_yukseklik', 960).value)
        self.world = dp('dunya', 'rk6_harita').value
        # kamera harita alaniyla ayni bolgeyi gorur (ortam.yaml harita: origin -1,-1, 16 x 12 m)
        self.cam_center = list(dp('kamera_merkez', [7.0, 5.0]).value)
        self.cam_z = float(dp('kamera_yukseklik_m', 30.0).value)
        self.cam_half_w = float(dp('kamera_yari_genislik_m', 8.0).value)
        if os.path.isdir(self.out):
            shutil.rmtree(self.out)
        os.makedirs(os.path.join(self.out, 'maps'))
        os.makedirs(os.path.join(self.out, 'ust'))
        self.log = open(os.path.join(self.out, 'log.jsonl'), 'w', encoding='utf-8')
        self.scan_f = open(os.path.join(self.out, 'scans.f32'), 'wb')
        self.lock = threading.Lock()
        self.n = {'map': 0, 'scan': 0, 'odom': 0, 'ust': 0}
        self.bridge = None
        self.cam_started = False

        latched = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(OccupancyGrid, '/map', self.on_map, latched)
        self.create_subscription(Odometry, '/odom', self.on_odom, 200)
        self.create_subscription(LaserScan, '/scan', self.on_scan, qos_profile_sensor_data)
        self.create_subscription(Path, '/kesif/yol', self.on_path, 10)
        self.create_subscription(Bool, '/kesif/tamamlandi', self.on_done, latched)
        self.create_subscription(Log, '/rosout', self.on_rosout, 100)
        # buyuk goruntu: guvenilir QoS (best-effort'ta parcalar dusuyor; rk6_thermal demo_recorder notu)
        self.create_subscription(Image, CAM_TOPIC, self.on_cam,
                                 QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE))
        self.create_timer(0.5, self.tick)
        self.create_timer(10.0, lambda: self.get_logger().info(f'kayit: {self.n}'))
        self.get_logger().info(f'kayit dizini: {self.out}')

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def write(self, rec):
        with self.lock:
            self.log.write(json.dumps(rec, ensure_ascii=False) + '\n')
            self.log.flush()

    # ------------------------------------------------------------ kamera
    def tick(self):
        if self.cam_started or self.now() <= 0.0:
            return
        self.cam_started = True
        if self.cam_on:
            threading.Thread(target=self.start_camera, daemon=True).start()
        else:
            open(os.path.join(self.out, 'hazir'), 'w').close()

    def start_camera(self):
        pose, hfov = ust_kamera(self.cam_center[0], self.cam_center[1], self.cam_z, self.cam_half_w)
        sdf = camera_sdf(CAM_NAME, pose, hfov, self.cam_w, self.cam_h, CAM_TOPIC)
        sdf = sdf.replace('<update_rate>2</update_rate>', f'<update_rate>{self.cam_hz:g}</update_rate>')
        r = subprocess.run(['ros2', 'run', 'ros_gz_sim', 'create', '-world', self.world, '-name', CAM_NAME,
                            '-string', sdf], capture_output=True, text=True, timeout=120)
        self.write({'t': self.now(), 'kind': 'bilgi', 'kamera_eklendi': r.returncode == 0,
                    'kamera': {'poz': pose, 'hfov': hfov, 'w': self.cam_w, 'h': self.cam_h,
                               'hz': self.cam_hz}})
        if r.returncode != 0:
            self.get_logger().error(f'kamera eklenemedi:\n{r.stdout}\n{r.stderr}')
            open(os.path.join(self.out, 'hazir'), 'w').close()
            return
        self.bridge = subprocess.Popen(['ros2', 'run', 'ros_gz_bridge', 'parameter_bridge',
                                        f'{CAM_TOPIC}@sensor_msgs/msg/Image[gz.msgs.Image'],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.get_logger().info(f'ustten kamera eklendi ({self.cam_w}x{self.cam_h}, {self.cam_hz:g} Hz)')

    def stop_camera(self):
        if self.bridge is not None:
            self.bridge.terminate()
            try:
                self.bridge.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.bridge.kill()
        if self.cam_on and self.cam_started:
            subprocess.run(['gz', 'service', '-s', f'/world/{self.world}/remove',
                            '--reqtype', 'gz.msgs.Entity', '--reptype', 'gz.msgs.Boolean', '--timeout', '3000',
                            '--req', f'name: "{CAM_NAME}" type: MODEL'], capture_output=True, text=True)

    def on_cam(self, msg):
        t = stamp_s(msg.header.stamp)
        a = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.width, -1)[:, :, :3]
        bgr = a[:, :, ::-1] if msg.encoding.lower().startswith('rgb') else a
        cv2.imwrite(os.path.join(self.out, 'ust', f'{int(round(t * 1e9)):016d}.jpg'), bgr,
                    [cv2.IMWRITE_JPEG_QUALITY, 92])
        self.n['ust'] += 1
        if self.n['ust'] == 1:
            open(os.path.join(self.out, 'hazir'), 'w').close()
            self.get_logger().info('ilk kamera karesi alindi: hazir')

    # ------------------------------------------------------------ veri
    def on_map(self, msg):
        t = stamp_s(msg.header.stamp)
        data = np.array(msg.data, dtype=np.int8).reshape(msg.info.height, msg.info.width)
        name = f'{int(round(t * 1e9)):016d}.npy'
        np.save(os.path.join(self.out, 'maps', name), data)
        self.n['map'] += 1
        self.write({'t': t, 'kind': 'map', 'dosya': name, 'res': msg.info.resolution,
                    'origin': [msg.info.origin.position.x, msg.info.origin.position.y],
                    'bilinen': int((data >= 0).sum())})

    def on_odom(self, msg):
        q = msg.pose.pose.orientation
        p = msg.pose.pose.position
        self.n['odom'] += 1
        self.write({'t': stamp_s(msg.header.stamp), 'kind': 'odom', 'x': p.x, 'y': p.y,
                    'yaw': yaw_from_quat(q.x, q.y, q.z, q.w)})

    def on_scan(self, msg):
        r = np.asarray(msg.ranges, dtype=np.float32)
        with self.lock:
            self.scan_f.write(r.tobytes())
            self.scan_f.flush()
        self.write({'t': stamp_s(msg.header.stamp), 'kind': 'scan', 'i': self.n['scan'], 'n': int(r.size),
                    'angle_min': msg.angle_min, 'angle_increment': msg.angle_increment,
                    'range_min': msg.range_min, 'range_max': msg.range_max})
        self.n['scan'] += 1

    def on_path(self, msg):
        pts = [[ps.pose.position.x, ps.pose.position.y] for ps in msg.poses]
        self.write({'t': stamp_s(msg.header.stamp), 'kind': 'yol', 'pts': pts})

    def on_done(self, msg):
        if msg.data:
            self.write({'t': self.now(), 'kind': 'bitti'})
            open(os.path.join(self.out, 'bitti'), 'w').close()
            self.get_logger().info('kesif tamamlandi olayi kaydedildi')

    def on_rosout(self, msg):
        if msg.name in ('kesif', 'harita_kaydet'):
            self.write({'t': self.now(), 'kind': 'kesif_log', 'dugum': msg.name, 'level': int(msg.level),
                        'msg': msg.msg})

    def close(self):
        self.stop_camera()
        with self.lock:
            self.log.close()
            self.scan_f.close()


def main():
    rclpy.init()
    node = VideoKaydedici()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    except Exception:  # noqa: BLE001  (Ctrl+C sirasinda baglam kapanirsa sessiz cik)
        if rclpy.ok():
            raise
    finally:
        print(f'kayit bitti: {node.n}', flush=True)
        node.close()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
